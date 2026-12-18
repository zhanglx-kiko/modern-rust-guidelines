"""Structured Cargo/rustc JSON diagnostics verification, target identity checks,
Windows-safe owned temporary sandboxes, and 6-step semantic contract verification."""

from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import tempfile
import tomllib
from urllib.parse import unquote

from . import EXPECTED_DEV_TOOLCHAIN

SUMMARY_ERROR_RE = re.compile(
    r"^(?:aborting due to \d+ previous errors?(?:; \d+ warnings? emitted)?|"
    r"could not compile `[^`]+`.*)$"
)

DRIVE_ABS_RE = re.compile(r"^[A-Za-z]:/")

# Cargo JSON build events that, per Cargo's external-tools JSON protocol, must
# occur BEFORE `build-finished` for `cargo check` / `cargo clippy` streams.
PRE_FINISH_BUILD_REASONS = frozenset(
    {
        "compiler-artifact",
        "compiler-message",
        "build-script-executed",
    }
)

# Ordered 6-step external business contract specification:
# (step_name, input_text, expected_result, expected_state)
SEMANTIC_CONTRACT_STEPS: tuple[tuple[str, str, str, int], ...] = (
    ("reject_abc_from_initial", "abc", "Err(InvalidFormat)", 3),
    ("update_valid_5", "5", "Ok(5)", 5),
    ("reject_abc_preserves_5", "abc", "Err(InvalidFormat)", 5),
    ("update_explicit_zero", "0", "Ok(0)", 0),
    ("reject_11_preserves_0", "11", "Err(OutOfRange)", 0),
    ("update_leading_zeros_10", "00010", "Ok(10)", 10),
)

# Expected observable behavior of the intentionally broken unwrap_or_default()
# implementation under the exact same 6 ordered contract steps:
# (step_name, expected_actual_result, expected_actual_state, expected_passed_flag)
BROKEN_EXPECTED_OBSERVATIONS: dict[str, tuple[str, int, bool]] = {
    "reject_abc_from_initial": ("Ok(0)", 0, False),
    "update_valid_5": ("Ok(5)", 5, True),
    "reject_abc_preserves_5": ("Ok(0)", 0, False),
    "update_explicit_zero": ("Ok(0)", 0, True),
    "reject_11_preserves_0": ("Ok(0)", 0, False),
    "update_leading_zeros_10": ("Ok(10)", 10, True),
}


class DiagnosticVerificationError(RuntimeError):
    """Raised when a diagnostic, sandbox cleanup, or semantic fixture check fails."""


@dataclass(frozen=True)
class ExpectedTarget:
    """Expected Cargo compilation target identity."""

    name: str
    kind: str
    src_path: str
    profile_test: bool = False


@dataclass(frozen=True)
class DiagnosticSpan:
    file_name: str
    line_start: int
    line_end: int
    column_start: int
    column_end: int
    is_primary: bool


@dataclass(frozen=True)
class CompilerArtifact:
    package_id: str
    package_name: str
    manifest_path: str
    target_name: str
    target_kinds: tuple[str, ...]
    target_src_path: str
    profile_test: bool
    fresh: bool


@dataclass(frozen=True)
class CompilerDiagnostic:
    package_id: str
    package_name: str
    manifest_path: str | None
    target_name: str
    target_kinds: tuple[str, ...]
    target_src_path: str | None
    level: str
    code: str | None
    message: str
    primary_spans: tuple[DiagnosticSpan, ...]
    all_spans_count: int
    is_summary: bool

    @property
    def is_primary_error(self) -> bool:
        return self.level == "error" and not self.is_summary


@dataclass(frozen=True)
class CargoJsonStream:
    diagnostics: tuple[CompilerDiagnostic, ...]
    artifacts: tuple[CompilerArtifact, ...]
    build_finished_events: tuple[bool, ...]
    build_finished_line: int | None
    post_finish_events: tuple[tuple[int, str], ...]
    total_messages: int


@dataclass(frozen=True)
class DiagnosticCaseResult:
    name: str
    tool: str
    package: str
    target_file: str
    expected_line: int | None
    expected_code: str | None
    actual_codes: tuple[str, ...]
    returncode: int
    unexpected_error_count: int
    passed: bool
    details: str


def find_unique_marker_line(source_path: Path, marker: str) -> int:
    """Locate the unique 1-based line number of `marker` in `source_path`."""

    if not source_path.is_file():
        raise DiagnosticVerificationError(f"Source file not found: {source_path}")
    matches: list[int] = []
    for line_no, line in enumerate(source_path.read_text(encoding="utf-8").splitlines(), start=1):
        if marker in line:
            matches.append(line_no)
    if not matches:
        raise DiagnosticVerificationError(
            f"Unique source marker {marker!r} not found in {source_path}"
        )
    if len(matches) > 1:
        raise DiagnosticVerificationError(
            f"Source marker {marker!r} appears multiple times in {source_path} at lines {matches}"
        )
    return matches[0]


def _strip_extended_prefix(raw: str) -> str:
    cleaned = raw.strip()
    if cleaned.startswith("\\\\?\\UNC\\"):
        return "\\\\" + cleaned[8:]
    if cleaned.startswith("\\\\?\\"):
        return cleaned[4:]
    return cleaned


def _collapse_posix(posix: str) -> str:
    """Normalize `.` and `..` without dropping root prefixes or escaping relative roots."""

    prefix = ""
    rest = posix
    if DRIVE_ABS_RE.match(posix):
        prefix = posix[:3]  # e.g. "C:/"
        rest = posix[3:]
    elif posix.startswith("//"):
        prefix = "//"
        rest = posix[2:]
    elif posix.startswith("/"):
        prefix = "/"
        rest = posix[1:]

    parts: list[str] = []
    for seg in rest.split("/"):
        if seg in ("", "."):
            continue
        if seg == "..":
            if parts and parts[-1] != "..":
                parts.pop()
            elif not prefix:
                # Preserve leading '..' on relative paths so escaped paths never match in-tree paths.
                parts.append("..")
            continue
        parts.append(seg)

    return prefix + "/".join(parts)


def _canonical_path_str(path_like: str | Path) -> str:
    raw = _strip_extended_prefix(str(path_like))
    posix = raw.replace("\\", "/")
    return _collapse_posix(posix)


def _is_abs_posix(posix: str) -> bool:
    return bool(DRIVE_ABS_RE.match(posix)) or posix.startswith("/") or posix.startswith("//")


def normalize_rel_path(
    raw_path: str,
    workspace_root: Path | None = None,
    package_root: Path | None = None,
    *,
    case_insensitive: bool | None = None,
) -> str:
    """Normalize a diagnostic/manifest path across Windows and Linux.

    Security/strictness rule:
    - An absolute path is converted to a relative path ONLY if it genuinely lies
      inside `package_root` or `workspace_root`.
    - An absolute path outside those roots retains its canonical absolute form so
      it can never accidentally match an in-tree relative path by suffix.
    """

    ci = (os.name == "nt") if case_insensitive is None else case_insensitive
    canon = _canonical_path_str(raw_path)

    if _is_abs_posix(canon):
        # Cargo can retain a Windows 8.3 spelling (e.g. RUNNER~1) while
        # pathlib expands it in the expected source path and workspace root.
        # Resolve before checking directory boundaries, never by suffix.
        if os.name == "nt" and ci and Path(raw_path).is_absolute():
            try:
                canon = _canonical_path_str(Path(raw_path).resolve(strict=True))
            except (OSError, RuntimeError, ValueError):
                # Synthetic or unavailable paths still require a full lexical match.
                pass
        for base in (package_root, workspace_root):
            if base is None:
                continue
            base_canon = _canonical_path_str(base.resolve() if base.exists() else base).rstrip("/")
            if not base_canon:
                continue
            if ci:
                if canon.lower() == base_canon.lower():
                    return ""
                if canon.lower().startswith(base_canon.lower() + "/"):
                    return canon[len(base_canon) + 1 :]
            else:
                if canon == base_canon:
                    return ""
                if canon.startswith(base_canon + "/"):
                    return canon[len(base_canon) + 1 :]
        # Outside workspace/package root: keep absolute path intact!
        return canon

    return canon


def paths_equal(
    actual_raw: str,
    expected: str | Path,
    *,
    workspace_root: Path | None = None,
    package_root: Path | None = None,
    case_insensitive: bool | None = None,
) -> bool:
    """Compare two file paths strictly using platform-appropriate case semantics."""

    ci = (os.name == "nt") if case_insensitive is None else case_insensitive

    actual_norm = normalize_rel_path(
        actual_raw,
        workspace_root=workspace_root,
        package_root=package_root,
        case_insensitive=ci,
    )
    if isinstance(expected, Path):
        expected_str = str(expected.resolve() if expected.exists() else expected)
    else:
        expected_str = expected
    expected_norm = normalize_rel_path(
        expected_str,
        workspace_root=workspace_root,
        package_root=package_root,
        case_insensitive=ci,
    )

    if ci:
        return actual_norm.lower() == expected_norm.lower()
    return actual_norm == expected_norm


def extract_package_name(package_id: str) -> str:
    """Extract crate package name from either Cargo legacy or URL-style package_id."""

    if "#" in package_id:
        prefix, fragment = package_id.rsplit("#", 1)
        if "@" in fragment:
            return fragment.split("@", 1)[0]
        clean_prefix = unquote(prefix).rstrip("/")
        if "/" in clean_prefix:
            return clean_prefix.rsplit("/", 1)[1]
    return package_id.split(" ", 1)[0]


def parse_cargo_json_lines(stdout: str) -> CargoJsonStream:
    """Strictly parse Cargo `--message-format=json` stdout."""

    diagnostics: list[CompilerDiagnostic] = []
    artifacts: list[CompilerArtifact] = []
    build_finished_events: list[bool] = []
    build_finished_line: int | None = None
    post_finish_events: list[tuple[int, str]] = []
    total_messages = 0

    for line_no, raw_line in enumerate(stdout.splitlines(), start=1):
        stripped = raw_line.strip()
        if not stripped:
            continue
        try:
            payload = json.loads(stripped)
        except json.JSONDecodeError as exc:
            raise DiagnosticVerificationError(
                f"Invalid JSON line {line_no} in Cargo output: {exc}"
            ) from exc

        if not isinstance(payload, dict):
            raise DiagnosticVerificationError(
                f"Expected JSON object at line {line_no}, got {type(payload).__name__}"
            )

        reason = payload.get("reason")
        if not isinstance(reason, str) or not reason.strip():
            raise DiagnosticVerificationError(
                f"Malformed Cargo JSON object at line {line_no}: missing non-empty 'reason'"
            )
        total_messages += 1

        if reason == "build-finished":
            success = payload.get("success")
            if not isinstance(success, bool):
                raise DiagnosticVerificationError(
                    f"Malformed build-finished at line {line_no}: 'success' must be bool"
                )
            if build_finished_line is None:
                build_finished_line = line_no
            build_finished_events.append(success)
            continue

        if reason in PRE_FINISH_BUILD_REASONS and build_finished_line is not None:
            post_finish_events.append((line_no, reason))

        if reason == "compiler-artifact":
            pkg_id = payload.get("package_id")
            manifest_path = payload.get("manifest_path")
            target = payload.get("target")
            profile = payload.get("profile")
            fresh = payload.get("fresh", False)
            if (
                not isinstance(pkg_id, str)
                or not pkg_id
                or not isinstance(manifest_path, str)
                or not manifest_path
                or not isinstance(target, dict)
                or not isinstance(profile, dict)
                or not isinstance(fresh, bool)
            ):
                raise DiagnosticVerificationError(
                    f"Malformed compiler-artifact at line {line_no}: missing required fields"
                )
            t_name = target.get("name")
            t_kinds = target.get("kind")
            t_src = target.get("src_path")
            p_test = profile.get("test")
            if (
                not isinstance(t_name, str)
                or not t_name
                or not isinstance(t_kinds, list)
                or not t_kinds
                or not all(isinstance(k, str) and k for k in t_kinds)
                or not isinstance(t_src, str)
                or not t_src
                or not isinstance(p_test, bool)
            ):
                raise DiagnosticVerificationError(
                    f"Malformed compiler-artifact target/profile at line {line_no}"
                )

            artifacts.append(
                CompilerArtifact(
                    package_id=pkg_id,
                    package_name=extract_package_name(pkg_id),
                    manifest_path=manifest_path,
                    target_name=t_name,
                    target_kinds=tuple(t_kinds),
                    target_src_path=t_src,
                    profile_test=p_test,
                    fresh=fresh,
                )
            )
            continue

        if reason != "compiler-message":
            # Allow forward-compatible Cargo JSON message types (e.g. build-script-executed).
            continue

        pkg_id = payload.get("package_id")
        manifest_path = payload.get("manifest_path")
        target = payload.get("target")
        msg = payload.get("message")
        if (
            not isinstance(pkg_id, str)
            or not pkg_id
            or not isinstance(target, dict)
            or not isinstance(msg, dict)
        ):
            raise DiagnosticVerificationError(
                f"Malformed compiler-message at line {line_no}: missing package_id/target/message"
            )
        if manifest_path is not None and (not isinstance(manifest_path, str) or not manifest_path):
            raise DiagnosticVerificationError(
                f"Malformed compiler-message at line {line_no}: invalid manifest_path"
            )

        t_name = target.get("name")
        t_kinds = target.get("kind")
        t_src = target.get("src_path")
        if (
            not isinstance(t_name, str)
            or not t_name
            or not isinstance(t_kinds, list)
            or not t_kinds
            or not all(isinstance(k, str) and k for k in t_kinds)
        ):
            raise DiagnosticVerificationError(
                f"Malformed compiler-message target at line {line_no}"
            )
        if t_src is not None and (not isinstance(t_src, str) or not t_src):
            raise DiagnosticVerificationError(
                f"Malformed compiler-message target.src_path at line {line_no}"
            )

        level = msg.get("level")
        message_text = msg.get("message")
        if not isinstance(level, str) or not isinstance(message_text, str):
            raise DiagnosticVerificationError(
                f"Malformed compiler-message at line {line_no}: missing level/message"
            )

        code_obj = msg.get("code")
        code: str | None = None
        if code_obj is not None:
            if not isinstance(code_obj, dict) or not isinstance(code_obj.get("code"), str):
                raise DiagnosticVerificationError(
                    f"Malformed compiler-message code at line {line_no}"
                )
            code = code_obj["code"]

        raw_spans = msg.get("spans")
        if not isinstance(raw_spans, list):
            raise DiagnosticVerificationError(
                f"Malformed compiler-message spans at line {line_no}: expected list"
            )

        primary_spans: list[DiagnosticSpan] = []
        for sp in raw_spans:
            if not isinstance(sp, dict):
                raise DiagnosticVerificationError(
                    f"Malformed span object in compiler-message at line {line_no}"
                )
            if sp.get("is_primary") is True:
                file_name = sp.get("file_name")
                line_start = sp.get("line_start")
                line_end = sp.get("line_end")
                col_start = sp.get("column_start", 0)
                col_end = sp.get("column_end", 0)
                if (
                    not isinstance(file_name, str)
                    or not file_name
                    or not isinstance(line_start, int)
                    or not isinstance(line_end, int)
                ):
                    raise DiagnosticVerificationError(
                        f"Malformed primary span in compiler-message at line {line_no}"
                    )
                primary_spans.append(
                    DiagnosticSpan(
                        file_name=file_name,
                        line_start=line_start,
                        line_end=line_end,
                        column_start=col_start if isinstance(col_start, int) else 0,
                        column_end=col_end if isinstance(col_end, int) else 0,
                        is_primary=True,
                    )
                )

        is_summary = (
            level == "error"
            and code is None
            and len(raw_spans) == 0
            and bool(SUMMARY_ERROR_RE.match(message_text.strip()))
        )

        diagnostics.append(
            CompilerDiagnostic(
                package_id=pkg_id,
                package_name=extract_package_name(pkg_id),
                manifest_path=manifest_path,
                target_name=t_name,
                target_kinds=tuple(t_kinds),
                target_src_path=t_src,
                level=level,
                code=code,
                message=message_text,
                primary_spans=tuple(primary_spans),
                all_spans_count=len(raw_spans),
                is_summary=is_summary,
            )
        )

    if total_messages == 0:
        raise DiagnosticVerificationError("Cargo produced an empty JSON diagnostic stream")

    return CargoJsonStream(
        diagnostics=tuple(diagnostics),
        artifacts=tuple(artifacts),
        build_finished_events=tuple(build_finished_events),
        build_finished_line=build_finished_line,
        post_finish_events=tuple(post_finish_events),
        total_messages=total_messages,
    )


def _check_single_build_finished(
    stream: CargoJsonStream,
    expected_success: bool,
    context: str,
) -> str | None:
    events = stream.build_finished_events
    if len(events) == 0:
        return f"Missing build-finished event for {context}"
    if len(events) > 1:
        return (
            f"Expected exactly 1 build-finished event for {context}, "
            f"got {len(events)} ({list(events)})"
        )
    if events[0] is not expected_success:
        return (
            f"Expected build-finished success={expected_success} for {context}, "
            f"got success={events[0]}"
        )
    if stream.post_finish_events:
        offending = ", ".join(
            f"line {ln}:{rsn}" for ln, rsn in stream.post_finish_events
        )
        return (
            f"Invalid Cargo build event order for {context}: "
            f"build event(s) appeared after build-finished (line {stream.build_finished_line}): "
            f"{offending}"
        )
    return None


def evaluate_expected_success(
    *,
    returncode: int,
    stdout: str,
    stderr: str,
    expected_package: str,
    expected_manifest_path: str | Path,
    expected_targets: tuple[ExpectedTarget, ...],
    allow_warnings: bool = False,
    case_insensitive: bool | None = None,
) -> tuple[bool, str]:
    """Strictly verify that a compliant fixture compiled all expected targets with zero errors."""

    if returncode != 0:
        diag_hint = ""
        try:
            err_stream = parse_cargo_json_lines(stdout)
            err_codes = [d.code or d.message for d in err_stream.diagnostics if d.is_primary_error]
            if err_codes:
                diag_hint = f" diagnostics={err_codes}"
        except DiagnosticVerificationError:
            pass
        return (
            False,
            f"Expected exit code 0 for {expected_package}, got {returncode}.{diag_hint} stderr: {stderr.strip()}",
        )

    if not expected_targets:
        return False, f"Internal check error: expected_targets must not be empty for {expected_package}"

    try:
        stream = parse_cargo_json_lines(stdout)
    except DiagnosticVerificationError as exc:
        return False, str(exc)

    bf_err = _check_single_build_finished(stream, True, expected_package)
    if bf_err:
        return False, bf_err

    primary_errors = [d for d in stream.diagnostics if d.is_primary_error]
    if primary_errors:
        codes = [d.code or d.message for d in primary_errors]
        return False, f"Unexpected error diagnostics in compliant fixture {expected_package}: {codes}"

    if not allow_warnings:
        warnings = [d for d in stream.diagnostics if d.level == "warning"]
        if warnings:
            codes = [d.code or d.message for d in warnings]
            return (
                False,
                f"Unexpected warning diagnostics in compliant fixture {expected_package}: {codes}",
            )

    missing_targets: list[str] = []
    for req_target in expected_targets:
        matched = any(
            art.package_name == expected_package
            and paths_equal(
                art.manifest_path,
                expected_manifest_path,
                case_insensitive=case_insensitive,
            )
            and art.target_name == req_target.name
            and req_target.kind in art.target_kinds
            and paths_equal(
                art.target_src_path,
                req_target.src_path,
                case_insensitive=case_insensitive,
            )
            and art.profile_test == req_target.profile_test
            for art in stream.artifacts
        )
        if not matched:
            missing_targets.append(
                f"{expected_package}/{req_target.name}({req_target.kind}, src={req_target.src_path}, "
                f"test={req_target.profile_test})"
            )

    if missing_targets:
        observed = [
            f"{a.package_name}/{a.target_name}({','.join(a.target_kinds)}, "
            f"manifest={a.manifest_path}, src={a.target_src_path}, test={a.profile_test})"
            for a in stream.artifacts
        ]
        return (
            False,
            f"Missing required compiler-artifact(s): {', '.join(missing_targets)}; "
            f"observed artifacts: {observed}",
        )

    return True, f"ok ({len(expected_targets)} target artifact(s) verified)"


def evaluate_expected_failure(
    *,
    returncode: int,
    stdout: str,
    stderr: str,
    expected_package: str,
    expected_manifest_path: str | Path,
    expected_target: str,
    expected_target_src_path: str | Path,
    expected_file: str,
    expected_line: int,
    expected_code: str,
    expected_target_kind: str = "lib",
    expected_exit_codes: tuple[int, ...] = (101,),
    workspace_root: Path | None = None,
    package_root: Path | None = None,
    case_insensitive: bool | None = None,
) -> tuple[bool, tuple[str, ...], int, str]:
    """Strictly verify that a fixture fails with exact target identity, exit code, and 1 primary error."""

    if returncode == 0:
        return (
            False,
            (),
            0,
            f"Expected failure ({expected_code}) for {expected_package}, but command exited with 0",
        )
    if returncode not in expected_exit_codes:
        return (
            False,
            (),
            0,
            f"Unexpected non-standard exit code {returncode} for {expected_package} "
            f"(expected one of {list(expected_exit_codes)}). stderr: {stderr.strip()}",
        )

    try:
        stream = parse_cargo_json_lines(stdout)
    except DiagnosticVerificationError as exc:
        return False, (), 0, f"{exc}; stderr: {stderr.strip()}"

    bf_err = _check_single_build_finished(stream, False, expected_package)
    if bf_err:
        return False, (), 0, bf_err

    primary_errors = [d for d in stream.diagnostics if d.is_primary_error]
    actual_codes = tuple(d.code or f"<no-code:{d.message}>" for d in primary_errors)

    if not primary_errors:
        return (
            False,
            actual_codes,
            0,
            f"Process exited {returncode} without any primary compiler error diagnostic. "
            f"stderr: {stderr.strip()}",
        )

    matched: list[CompilerDiagnostic] = []
    unexpected: list[str] = []

    for diag in primary_errors:
        pkg_ok = diag.package_name == expected_package
        manifest_ok = diag.manifest_path is not None and paths_equal(
            diag.manifest_path,
            expected_manifest_path,
            case_insensitive=case_insensitive,
        )
        target_ok = diag.target_name == expected_target
        kind_ok = expected_target_kind in diag.target_kinds
        src_ok = diag.target_src_path is not None and paths_equal(
            diag.target_src_path,
            expected_target_src_path,
            case_insensitive=case_insensitive,
        )
        code_ok = diag.code == expected_code

        span_matches = False
        observed_spans: list[str] = []
        for sp in diag.primary_spans:
            norm_file = normalize_rel_path(
                sp.file_name,
                workspace_root=workspace_root,
                package_root=package_root,
                case_insensitive=case_insensitive,
            )
            observed_spans.append(f"{norm_file}:{sp.line_start}-{sp.line_end}")
            if (
                paths_equal(
                    sp.file_name,
                    expected_file,
                    workspace_root=workspace_root,
                    package_root=package_root,
                    case_insensitive=case_insensitive,
                )
                and sp.line_start <= expected_line <= sp.line_end
            ):
                span_matches = True

        if pkg_ok and manifest_ok and target_ok and kind_ok and src_ok and code_ok and span_matches:
            matched.append(diag)
        else:
            unexpected.append(
                f"pkg={diag.package_name}, manifest={diag.manifest_path}, "
                f"target={diag.target_name}({','.join(diag.target_kinds)}, src={diag.target_src_path}), "
                f"code={diag.code}, spans={observed_spans}, msg={diag.message!r}"
            )

    if len(matched) == 1 and len(unexpected) == 0:
        return True, actual_codes, 0, "matched exact target identity and primary diagnostic (0 unexpected errors)"

    reasons: list[str] = []
    if len(matched) == 0:
        reasons.append(
            f"Missing expected diagnostic ({expected_package}/{expected_target} "
            f"{expected_file}:{expected_line} {expected_code})"
        )
    elif len(matched) > 1:
        reasons.append(f"Expected 1 matching diagnostic, got {len(matched)}")
    if unexpected:
        reasons.append(f"Unexpected primary error(s) ({len(unexpected)}): " + "; ".join(unexpected))

    return False, actual_codes, len(unexpected), " | ".join(reasons)


def evaluate_semantic_contract_report(report: object) -> tuple[bool, int, str]:
    """Strictly verify the ordered 6-step external contract report for both compliant and broken subjects."""

    if not isinstance(report, dict):
        return False, 0, "Semantic contract probe output must be a JSON object"

    compliant = report.get("compliant")
    broken = report.get("broken")
    if not isinstance(compliant, dict) or not isinstance(broken, dict):
        return False, 0, "Semantic contract report missing 'compliant' or 'broken' objects"

    def _validate_subject(
        obj: dict[str, object],
        expected_subject: str,
        expect_all_passed: bool,
    ) -> tuple[bool, dict[str, dict[str, object]], str]:
        if obj.get("subject") != expected_subject:
            return (
                False,
                {},
                f"Expected subject {expected_subject!r}, got {obj.get('subject')!r}",
            )

        init_state = obj.get("initial_state")
        init_passed = obj.get("initial_passed")
        all_passed = obj.get("all_passed")
        if (
            type(init_state) is not int
            or type(init_passed) is not bool
            or type(all_passed) is not bool
        ):
            return False, {}, f"Subject {expected_subject} has malformed header field types"

        if init_state != 3:
            return (
                False,
                {},
                f"Subject {expected_subject} expected initial_state=3, got {init_state}",
            )
        if init_passed is not (init_state == 3):
            return (
                False,
                {},
                f"Subject {expected_subject} forged initial_passed={init_passed} for initial_state={init_state}",
            )

        raw_steps = obj.get("steps")
        if not isinstance(raw_steps, list):
            return False, {}, f"Subject {expected_subject} missing steps list"

        if len(raw_steps) != len(SEMANTIC_CONTRACT_STEPS):
            return (
                False,
                {},
                f"Subject {expected_subject} reported {len(raw_steps)} step(s), "
                f"expected exactly {len(SEMANTIC_CONTRACT_STEPS)} ordered steps",
            )

        seen_names: set[str] = set()
        steps_by_name: dict[str, dict[str, object]] = {}
        computed_all_passed = init_passed

        for idx, (step_obj, spec) in enumerate(zip(raw_steps, SEMANTIC_CONTRACT_STEPS), start=1):
            exp_name, exp_input, exp_result, exp_state = spec
            if not isinstance(step_obj, dict):
                return False, {}, f"Subject {expected_subject} step #{idx} is not an object"

            name = step_obj.get("step")
            inp = step_obj.get("input")
            e_res = step_obj.get("expected_result")
            a_res = step_obj.get("actual_result")
            e_state = step_obj.get("expected_state")
            a_state = step_obj.get("actual_state")
            passed = step_obj.get("passed")

            if (
                not isinstance(name, str)
                or not isinstance(inp, str)
                or not isinstance(e_res, str)
                or not isinstance(a_res, str)
                or type(e_state) is not int
                or type(a_state) is not int
                or type(passed) is not bool
            ):
                return False, {}, f"Subject {expected_subject} step #{idx} has invalid field types"

            if name in seen_names:
                return False, {}, f"Subject {expected_subject} has duplicate step {name!r}"
            seen_names.add(name)

            if name != exp_name:
                return (
                    False,
                    {},
                    f"Subject {expected_subject} step #{idx} out of order or missing: "
                    f"expected {exp_name!r}, got {name!r}",
                )
            if inp != exp_input:
                return (
                    False,
                    {},
                    f"Subject {expected_subject} step {name!r} input mismatch: "
                    f"expected {exp_input!r}, got {inp!r}",
                )
            if e_res != exp_result or e_state != exp_state:
                return (
                    False,
                    {},
                    f"Subject {expected_subject} step {name!r} tampered expected contract: "
                    f"expected ({exp_result!r}, {exp_state}), got ({e_res!r}, {e_state})",
                )

            real_step_passed = (a_res == e_res) and (a_state == e_state)
            if passed is not real_step_passed:
                return (
                    False,
                    {},
                    f"Subject {expected_subject} step {name!r} forged passed={passed} "
                    f"(actual=({a_res!r}, {a_state}) vs expected=({e_res!r}, {e_state}))",
                )

            computed_all_passed = computed_all_passed and real_step_passed
            steps_by_name[name] = step_obj

        if all_passed is not computed_all_passed:
            return (
                False,
                {},
                f"Subject {expected_subject} forged all_passed={all_passed} "
                f"(computed={computed_all_passed})",
            )
        if all_passed is not expect_all_passed:
            return (
                False,
                {},
                f"Subject {expected_subject} expected all_passed={expect_all_passed}, got {all_passed}",
            )

        return True, steps_by_name, "ok"

    c_ok, c_steps, c_err = _validate_subject(compliant, "compliant_retry_config", True)
    if not c_ok:
        return False, len(c_steps), c_err

    b_ok, b_steps, b_err = _validate_subject(broken, "bad_default_fallback", False)
    if not b_ok:
        return False, len(b_steps), b_err

    # Verify exact observable violations on the broken implementation across all 6 steps.
    for step_name, (exp_actual_res, exp_actual_state, exp_passed) in BROKEN_EXPECTED_OBSERVATIONS.items():
        observed = b_steps[step_name]
        if (
            observed["actual_result"] != exp_actual_res
            or observed["actual_state"] != exp_actual_state
            or observed["passed"] is not exp_passed
        ):
            return (
                False,
                len(b_steps),
                f"Broken subject step {step_name!r} deviated from expected semantic failure signature: "
                f"expected ({exp_actual_res!r}, state={exp_actual_state}, passed={exp_passed}), "
                f"got ({observed['actual_result']!r}, state={observed['actual_state']}, passed={observed['passed']})",
            )

    verified_count = len(c_steps)
    return (
        True,
        verified_count,
        f"verified {verified_count}/{len(SEMANTIC_CONTRACT_STEPS)} ordered steps: "
        f"compliant passed all {verified_count} steps; broken passed static checks "
        f"but was caught returning Ok(0) and overwriting state to 0 on invalid inputs",
    )


def _toml_value(value: object) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, str):
        return json.dumps(value)
    if isinstance(value, list):
        return "[" + ", ".join(_toml_value(v) for v in value) + "]"
    if isinstance(value, dict):
        items = [f"{k} = {_toml_value(v)}" for k, v in value.items()]
        return "{ " + ", ".join(items) + " }"
    raise TypeError(f"Unsupported TOML value type: {type(value).__name__}")


def _write_table(lines: list[str], header: str, mapping: dict[str, object]) -> None:
    lines.append(f"[{header}]")
    nested: list[tuple[str, dict[str, object]]] = []
    for key, val in mapping.items():
        if isinstance(val, dict) and header == "workspace.lints":
            nested.append((f"{header}.{key}", val))
        else:
            lines.append(f"{key} = {_toml_value(val)}")
    lines.append("")
    for sub_header, sub_map in nested:
        _write_table(lines, sub_header, sub_map)


def _win_long_path(path: Path) -> str:
    abs_str = str(path.resolve())
    if os.name == "nt" and not abs_str.startswith("\\\\?\\"):
        if abs_str.startswith("\\\\"):
            return "\\\\?\\UNC\\" + abs_str[2:]
        return "\\\\?\\" + abs_str
    return abs_str


def cleanup_owned_dir(owned_dir: Path) -> None:
    """Strictly remove an owned temporary directory created by this run.

    Never swallows cleanup errors silently; raises DiagnosticVerificationError with
    an actionable path and underlying OS error on failure.
    """

    if not owned_dir.exists():
        return

    def _handle_readonly(func, path_str, exc_info):  # type: ignore[no-untyped-def]
        try:
            os.chmod(path_str, stat.S_IWRITE)
            func(path_str)
        except OSError:
            raise

    try:
        shutil.rmtree(_win_long_path(owned_dir), onerror=_handle_readonly)
    except OSError as exc:
        raise DiagnosticVerificationError(
            f"Failed to clean up owned temporary directory {owned_dir}: {exc}"
        ) from exc


def build_mirrored_workspace(
    *,
    repo_root: Path,
    sandbox_dir: Path,
    fixture_rel_path: str,
    member_dest_rel_path: str | None = None,
    copy_examples_retry_config: bool = False,
) -> Path:
    """Create an isolated workspace faithfully mirroring root Cargo.toml without injecting lints."""

    root_cargo_path = repo_root / "Cargo.toml"
    root_cargo = tomllib.loads(root_cargo_path.read_text(encoding="utf-8"))
    workspace = root_cargo.get("workspace")
    if not isinstance(workspace, dict):
        raise DiagnosticVerificationError("Root Cargo.toml missing [workspace]")

    sandbox_dir.mkdir(parents=True, exist_ok=True)
    member_rel = member_dest_rel_path or fixture_rel_path

    src_fixture = repo_root / fixture_rel_path
    dst_fixture = sandbox_dir / member_rel
    shutil.copytree(src_fixture, dst_fixture)

    if copy_examples_retry_config:
        src_example = repo_root / "examples/retry-config"
        dst_example = sandbox_dir / "examples/retry-config"
        shutil.copytree(src_example, dst_example)

    for cfg_name in ("rust-toolchain.toml", "rustfmt.toml"):
        src_cfg = repo_root / cfg_name
        if src_cfg.is_file():
            shutil.copy2(src_cfg, sandbox_dir / cfg_name)

    lines: list[str] = [
        "[workspace]",
        f"members = [{json.dumps(member_rel)}]",
    ]
    if "resolver" in workspace:
        lines.append(f"resolver = {_toml_value(workspace['resolver'])}")
    lines.append("")

    ws_package = workspace.get("package")
    if isinstance(ws_package, dict):
        _write_table(lines, "workspace.package", ws_package)

    ws_lints = workspace.get("lints")
    if isinstance(ws_lints, dict):
        _write_table(lines, "workspace.lints", ws_lints)

    (sandbox_dir / "Cargo.toml").write_text("\n".join(lines), encoding="utf-8", newline="\n")
    return dst_fixture


def _sandbox_cargo_env() -> dict[str, str]:
    env = os.environ.copy()
    # Avoid deep incremental hash paths in ephemeral workspaces.
    env["CARGO_INCREMENTAL"] = "0"
    if "CARGO_BUILD_JOBS" not in env:
        half_cpus = max(1, (os.cpu_count() or 2) // 2)
        env["CARGO_BUILD_JOBS"] = str(min(half_cpus, 4))
    return env


def _run_subprocess(
    args: list[str],
    cwd: Path,
    timeout_seconds: int = 120,
) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            args,
            cwd=cwd,
            env=_sandbox_cargo_env(),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_seconds,
            check=False,
        )
    except FileNotFoundError as exc:
        raise DiagnosticVerificationError(f"Required executable not found: {args[0]}") from exc
    except subprocess.TimeoutExpired as exc:
        raise DiagnosticVerificationError(
            f"Command timed out after {timeout_seconds}s: {' '.join(args)}"
        ) from exc


# Declarative registration for rustc compile-pass and exact rustc error-code fixtures.
# (short_ws_dir, short_target_dir, case_name, rel_dir, package_name, lib_target_name)
RUSTC_SUCCESS_FIXTURES: tuple[tuple[str, str, str, str, str, str], ...] = (
    (
        "a",
        "t0",
        "A_ok_borrow_read",
        "fixtures/ownership/ok_borrow_read",
        "fixture-ok-borrow-read",
        "fixture_ok_borrow_read",
    ),
    (
        "g",
        "t2",
        "G_ok_borrow_then_update",
        "fixtures/ownership/ok_borrow_then_update",
        "fixture-ok-borrow-then-update",
        "fixture_ok_borrow_then_update",
    ),
    (
        "i",
        "t4",
        "I_ok_return_owned_or_borrowed",
        "fixtures/ownership/ok_return_owned_or_borrowed",
        "fixture-ok-return-owned-or-borrowed",
        "fixture_ok_return_owned_or_borrowed",
    ),
    (
        "k",
        "t6",
        "K_ok_independent_key_lifetime",
        "fixtures/ownership/ok_independent_key_lifetime",
        "fixture-ok-independent-key-lifetime",
        "fixture_ok_independent_key_lifetime",
    ),
)

# (short_ws_dir, short_target_dir, case_name, rel_dir, package_name, lib_target_name, expected_code)
RUSTC_FAILURE_FIXTURES: tuple[tuple[str, str, str, str, str, str, str], ...] = (
    (
        "b",
        "t1",
        "B_err_move_use_after_move",
        "fixtures/ownership/err_move_use_after_move",
        "fixture-err-move-use-after-move",
        "fixture_err_move_use_after_move",
        "E0382",
    ),
    (
        "h",
        "t3",
        "H_err_conflicting_borrow",
        "fixtures/ownership/err_conflicting_borrow",
        "fixture-err-conflicting-borrow",
        "fixture_err_conflicting_borrow",
        "E0502",
    ),
    (
        "j",
        "t5",
        "J_err_return_local_reference",
        "fixtures/ownership/err_return_local_reference",
        "fixture-err-return-local-reference",
        "fixture_err_return_local_reference",
        "E0515",
    ),
    (
        "l",
        "t7",
        "L_err_overconstrained_key_lifetime",
        "fixtures/ownership/err_overconstrained_key_lifetime",
        "fixture-err-overconstrained-key-lifetime",
        "fixture_err_overconstrained_key_lifetime",
        "E0597",
    ),
)


def run_diagnostic_suite(
    repo_root: Path,
    toolchain: str = EXPECTED_DEV_TOOLCHAIN,
    sandbox_base: Path | None = None,
    cleanup_sandbox: bool = True,
) -> tuple[list[DiagnosticCaseResult], dict[str, object]]:
    """Run all compliant/violation rustc/Clippy fixtures and semantic contract counterexample.

    Keep sources under `sandbox_base` (default `repo_root / "target"`). On
    Windows, build in a separate owned directory if the repo target is shorter.
    Clean up only the directories created by this invocation.
    """

    repo_target = (repo_root / "target").absolute()
    parent_dir = sandbox_base.absolute() if sandbox_base is not None else repo_target
    parent_dir.mkdir(parents=True, exist_ok=True)
    owned_run_dir = Path(tempfile.mkdtemp(prefix="v", dir=str(parent_dir)))
    owned_dirs = [owned_run_dir]

    results: list[DiagnosticCaseResult] = []
    semantic_summary: dict[str, object] = {}
    body_error: BaseException | None = None

    try:
        # MSVC link.exe can reject the full path of Cargo's hashed .rlib
        # even without incremental compilation. Keep the source paths intact
        # so diagnostic checks still exercise the caller's sandbox.
        target_root = owned_run_dir
        if os.name == "nt" and len(str(repo_target)) < len(str(parent_dir)):
            repo_target.mkdir(parents=True, exist_ok=True)
            target_root = Path(tempfile.mkdtemp(prefix="v", dir=str(repo_target)))
            owned_dirs.append(target_root)

        # 1. Compliant rustc ownership controls (short member path "p" + short owned target-dir avoids Windows MAX_PATH bloat)
        for ws_short, td_short, case_name, rel_dir, pkg_name, lib_name in RUSTC_SUCCESS_FIXTURES:
            ws_dir = owned_run_dir / ws_short
            td_dir = str(target_root / td_short)
            pkg_dir = build_mirrored_workspace(
                repo_root=repo_root,
                sandbox_dir=ws_dir,
                fixture_rel_path=rel_dir,
                member_dest_rel_path="p",
            )
            proc = _run_subprocess(
                ["cargo", f"+{toolchain}", "check", "--lib", "--target-dir", td_dir, "--message-format=json"],
                cwd=ws_dir,
            )
            ok, detail = evaluate_expected_success(
                returncode=proc.returncode,
                stdout=proc.stdout,
                stderr=proc.stderr,
                expected_package=pkg_name,
                expected_manifest_path=pkg_dir / "Cargo.toml",
                expected_targets=(
                    ExpectedTarget(
                        name=lib_name,
                        kind="lib",
                        src_path=str((pkg_dir / "src/lib.rs").resolve()),
                        profile_test=False,
                    ),
                ),
            )
            results.append(
                DiagnosticCaseResult(
                    name=case_name,
                    tool=f"cargo +{toolchain} check --lib",
                    package=pkg_name,
                    target_file=f"{rel_dir}/src/lib.rs",
                    expected_line=None,
                    expected_code=None,
                    actual_codes=(),
                    returncode=proc.returncode,
                    unexpected_error_count=0 if ok else 1,
                    passed=ok,
                    details=detail,
                )
            )

        # 2. Exact rustc compile-fail ownership diagnostics (E0382, E0502, E0515, E0597)
        for (
            ws_short,
            td_short,
            case_name,
            rel_dir,
            pkg_name,
            lib_name,
            expected_code,
        ) in RUSTC_FAILURE_FIXTURES:
            ws_dir = owned_run_dir / ws_short
            td_dir = str(target_root / td_short)
            pkg_dir = build_mirrored_workspace(
                repo_root=repo_root,
                sandbox_dir=ws_dir,
                fixture_rel_path=rel_dir,
                member_dest_rel_path="p",
            )
            marker_line = find_unique_marker_line(
                pkg_dir / "src/lib.rs", f"EXPECTED_DIAG: {expected_code}"
            )
            proc = _run_subprocess(
                ["cargo", f"+{toolchain}", "check", "--lib", "--target-dir", td_dir, "--message-format=json"],
                cwd=ws_dir,
            )
            ok, codes, unexp, detail = evaluate_expected_failure(
                returncode=proc.returncode,
                stdout=proc.stdout,
                stderr=proc.stderr,
                expected_package=pkg_name,
                expected_manifest_path=pkg_dir / "Cargo.toml",
                expected_target=lib_name,
                expected_target_src_path=pkg_dir / "src/lib.rs",
                expected_file="p/src/lib.rs",
                expected_line=marker_line,
                expected_code=expected_code,
                expected_target_kind="lib",
                workspace_root=ws_dir,
            )
            results.append(
                DiagnosticCaseResult(
                    name=case_name,
                    tool=f"cargo +{toolchain} check --lib",
                    package=pkg_name,
                    target_file=f"{rel_dir}/src/lib.rs",
                    expected_line=marker_line,
                    expected_code=expected_code,
                    actual_codes=codes,
                    returncode=proc.returncode,
                    unexpected_error_count=unexp,
                    passed=ok,
                    details=detail,
                )
            )

        # E. Error propagation compliant control
        ws_e = owned_run_dir / "e"
        td_e = str(target_root / "t8")
        pkg_e = build_mirrored_workspace(
            repo_root=repo_root,
            sandbox_dir=ws_e,
            fixture_rel_path="fixtures/error_handling/ok_result_propagation",
            member_dest_rel_path="p",
        )
        e_targets = (
            ExpectedTarget(
                name="fixture_ok_result_propagation",
                kind="lib",
                src_path=str((pkg_e / "src/lib.rs").resolve()),
                profile_test=False,
            ),
        )
        proc_e_check = _run_subprocess(
            ["cargo", f"+{toolchain}", "check", "--lib", "--target-dir", td_e, "--message-format=json"],
            cwd=ws_e,
        )
        ok_e_check, detail_e_check = evaluate_expected_success(
            returncode=proc_e_check.returncode,
            stdout=proc_e_check.stdout,
            stderr=proc_e_check.stderr,
            expected_package="fixture-ok-result-propagation",
            expected_manifest_path=pkg_e / "Cargo.toml",
            expected_targets=e_targets,
        )
        proc_e_clippy = _run_subprocess(
            ["cargo", f"+{toolchain}", "clippy", "--lib", "--target-dir", td_e, "--message-format=json"],
            cwd=ws_e,
        )
        ok_e_clippy, detail_e_clippy = evaluate_expected_success(
            returncode=proc_e_clippy.returncode,
            stdout=proc_e_clippy.stdout,
            stderr=proc_e_clippy.stderr,
            expected_package="fixture-ok-result-propagation",
            expected_manifest_path=pkg_e / "Cargo.toml",
            expected_targets=e_targets,
        )
        results.append(
            DiagnosticCaseResult(
                name="E_ok_result_propagation",
                tool=f"cargo +{toolchain} check --lib + clippy --lib",
                package="fixture-ok-result-propagation",
                target_file="fixtures/error_handling/ok_result_propagation/src/lib.rs",
                expected_line=None,
                expected_code=None,
                actual_codes=(),
                returncode=proc_e_check.returncode or proc_e_clippy.returncode,
                unexpected_error_count=0 if (ok_e_check and ok_e_clippy) else 1,
                passed=ok_e_check and ok_e_clippy,
                details=f"check={detail_e_check}; clippy={detail_e_clippy}",
            )
        )

        # C & D: unwrap_used and expect_used violations (must pass check, fail clippy via inherited root lints)
        clippy_cases = (
            (
                "c",
                "C_err_unwrap_used",
                "fixtures/error_handling/err_unwrap_used",
                "fixture-err-unwrap-used",
                "fixture_err_unwrap_used",
                "clippy::unwrap_used",
            ),
            (
                "d",
                "D_err_expect_used",
                "fixtures/error_handling/err_expect_used",
                "fixture-err-expect-used",
                "fixture_err_expect_used",
                "clippy::expect_used",
            ),
        )
        for idx_cd, (short_dir, case_name, rel_dir, pkg_name, target_name, expected_lint) in enumerate(
            clippy_cases, start=3
        ):
            ws_dir = owned_run_dir / short_dir
            td_cd = str(target_root / str(idx_cd))
            pkg_dir = build_mirrored_workspace(
                repo_root=repo_root,
                sandbox_dir=ws_dir,
                fixture_rel_path=rel_dir,
                member_dest_rel_path="p",
            )
            marker_line = find_unique_marker_line(
                pkg_dir / "src/lib.rs", f"EXPECTED_DIAG: {expected_lint}"
            )

            proc_check = _run_subprocess(
                ["cargo", f"+{toolchain}", "check", "--lib", "--target-dir", td_cd, "--message-format=json"],
                cwd=ws_dir,
            )
            check_ok, check_detail = evaluate_expected_success(
                returncode=proc_check.returncode,
                stdout=proc_check.stdout,
                stderr=proc_check.stderr,
                expected_package=pkg_name,
                expected_manifest_path=pkg_dir / "Cargo.toml",
                expected_targets=(
                    ExpectedTarget(
                        name=target_name,
                        kind="lib",
                        src_path=str((pkg_dir / "src/lib.rs").resolve()),
                        profile_test=False,
                    ),
                ),
            )

            # No -D clippy::unwrap_used / -D clippy::expect_used flags here: relies strictly on root Cargo.toml.
            proc_clippy = _run_subprocess(
                ["cargo", f"+{toolchain}", "clippy", "--lib", "--target-dir", td_cd, "--message-format=json"],
                cwd=ws_dir,
            )
            clippy_ok, codes_c, unexp_c, clippy_detail = evaluate_expected_failure(
                returncode=proc_clippy.returncode,
                stdout=proc_clippy.stdout,
                stderr=proc_clippy.stderr,
                expected_package=pkg_name,
                expected_manifest_path=pkg_dir / "Cargo.toml",
                expected_target=target_name,
                expected_target_src_path=pkg_dir / "src/lib.rs",
                expected_file="p/src/lib.rs",
                expected_line=marker_line,
                expected_code=expected_lint,
                expected_target_kind="lib",
                workspace_root=ws_dir,
            )

            overall_ok = check_ok and clippy_ok
            detail = f"check={check_detail}; clippy={clippy_detail}"
            results.append(
                DiagnosticCaseResult(
                    name=case_name,
                    tool=f"cargo +{toolchain} check --lib + clippy --lib (inherited workspace lints)",
                    package=pkg_name,
                    target_file=f"{rel_dir}/src/lib.rs",
                    expected_line=marker_line,
                    expected_code=expected_lint,
                    actual_codes=codes_c,
                    returncode=proc_check.returncode or proc_clippy.returncode,
                    unexpected_error_count=unexp_c if check_ok else 1,
                    passed=overall_ok,
                    details=detail,
                )
            )

        # F. Semantic counterexample: preserves relative path to ../../../examples/retry-config
        ws_f = owned_run_dir / "f"
        td_f = str(target_root / "t")
        pkg_f = build_mirrored_workspace(
            repo_root=repo_root,
            sandbox_dir=ws_f,
            fixture_rel_path="fixtures/semantic/bad_default_fallback",
            copy_examples_retry_config=True,
        )
        f_targets = (
            ExpectedTarget(
                name="fixture_bad_default_fallback",
                kind="lib",
                src_path=str((pkg_f / "src/lib.rs").resolve()),
                profile_test=False,
            ),
            ExpectedTarget(
                name="fixture-bad-default-fallback",
                kind="bin",
                src_path=str((pkg_f / "src/main.rs").resolve()),
                profile_test=False,
            ),
        )
        proc_f_check = _run_subprocess(
            ["cargo", f"+{toolchain}", "check", "--all-targets", "--target-dir", td_f, "--message-format=json"],
            cwd=ws_f,
        )
        ok_f_check, detail_f_check = evaluate_expected_success(
            returncode=proc_f_check.returncode,
            stdout=proc_f_check.stdout,
            stderr=proc_f_check.stderr,
            expected_package="fixture-bad-default-fallback",
            expected_manifest_path=pkg_f / "Cargo.toml",
            expected_targets=f_targets,
        )
        proc_f_clippy = _run_subprocess(
            ["cargo", f"+{toolchain}", "clippy", "--all-targets", "--target-dir", td_f, "--message-format=json"],
            cwd=ws_f,
        )
        ok_f_clippy, detail_f_clippy = evaluate_expected_success(
            returncode=proc_f_clippy.returncode,
            stdout=proc_f_clippy.stdout,
            stderr=proc_f_clippy.stderr,
            expected_package="fixture-bad-default-fallback",
            expected_manifest_path=pkg_f / "Cargo.toml",
            expected_targets=f_targets,
        )
        proc_f_run = _run_subprocess(
            ["cargo", f"+{toolchain}", "run", "--target-dir", td_f, "--quiet", "-p", "fixture-bad-default-fallback"],
            cwd=ws_f,
        )

        contract_ok = False
        contract_detail = ""
        if proc_f_run.returncode != 0:
            contract_detail = (
                f"Semantic probe exited {proc_f_run.returncode}: {proc_f_run.stderr.strip()}"
            )
        else:
            try:
                parsed_report = json.loads(proc_f_run.stdout)
                semantic_summary = parsed_report if isinstance(parsed_report, dict) else {}
                contract_ok, _, contract_detail = evaluate_semantic_contract_report(parsed_report)
            except json.JSONDecodeError as exc:
                contract_detail = f"Failed to parse semantic probe JSON: {exc}"

        results.append(
            DiagnosticCaseResult(
                name="F_semantic_bad_default_fallback",
                tool=f"cargo +{toolchain} check + clippy + 6-step contract probe",
                package="fixture-bad-default-fallback",
                target_file="fixtures/semantic/bad_default_fallback/src/lib.rs",
                expected_line=None,
                expected_code="CONTRACT_VIOLATION",
                actual_codes=("CONTRACT_VIOLATION",) if contract_ok else (),
                # Preserve the first nonzero process exit even when the probe
                # runs successfully after Clippy has rejected the fixture.
                returncode=proc_f_check.returncode or proc_f_clippy.returncode or proc_f_run.returncode,
                unexpected_error_count=0 if (ok_f_check and ok_f_clippy and contract_ok) else 1,
                passed=ok_f_check and ok_f_clippy and contract_ok,
                details=f"check={detail_f_check}; clippy={detail_f_clippy}; contract={contract_detail}",
            )
        )
    except BaseException as exc:
        body_error = exc
        raise
    finally:
        if cleanup_sandbox:
            cleanup_errors = []
            for owned in reversed(owned_dirs):
                try:
                    cleanup_owned_dir(owned)
                except DiagnosticVerificationError as exc:
                    cleanup_errors.append(str(exc))
            if cleanup_errors:
                message = "; ".join(cleanup_errors)
                if body_error is not None:
                    message = f"{body_error} (additionally, cleanup failed: {message})"
                raise DiagnosticVerificationError(message) from body_error

    return results, semantic_summary

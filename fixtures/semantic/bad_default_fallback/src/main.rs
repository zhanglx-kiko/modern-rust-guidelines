#![forbid(unsafe_code)]

use fixture_bad_default_fallback::{BadRetryConfig, ContractReport, StepCheck, evaluate_contract};
use retry_config::{RetryConfig, RetryConfigError};

fn format_result(res: Result<u8, RetryConfigError>) -> String {
    match res {
        Ok(value) => format!("Ok({value})"),
        Err(err) => format!("Err({err:?})"),
    }
}

fn format_step_json(step: &StepCheck) -> String {
    format!(
        "{{\"step\":\"{}\",\"input\":\"{}\",\"expected_result\":\"{}\",\"actual_result\":\"{}\",\"expected_state\":{},\"actual_state\":{},\"passed\":{}}}",
        step.step,
        step.input,
        format_result(step.expected_result),
        format_result(step.actual_result),
        step.expected_state,
        step.actual_state,
        step.passed
    )
}

fn format_report_json(report: &ContractReport) -> String {
    let steps_json: Vec<String> = report.steps.iter().map(format_step_json).collect();
    format!(
        "{{\"subject\":\"{}\",\"initial_state\":{},\"initial_passed\":{},\"all_passed\":{},\"steps\":[{}]}}",
        report.subject,
        report.initial_state,
        report.initial_passed,
        report.all_passed,
        steps_json.join(",")
    )
}

fn main() {
    let mut compliant = RetryConfig::new();
    let compliant_report = evaluate_contract("compliant_retry_config", &mut compliant);

    let mut broken = BadRetryConfig::new();
    let broken_report = evaluate_contract("bad_default_fallback", &mut broken);

    println!(
        "{{\"compliant\":{},\"broken\":{}}}",
        format_report_json(&compliant_report),
        format_report_json(&broken_report)
    );
}

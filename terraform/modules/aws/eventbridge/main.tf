variable "name" {}
variable "region" { default = "us-east-1" }
variable "schedule" { default = "rate(5 minutes)" }
variable "target_arn" {}
provider "aws" { region = var.region }

resource "aws_cloudwatch_event_rule" "this" {
  name                = var.name
  schedule_expression = var.schedule
}
resource "aws_cloudwatch_event_target" "this" {
  rule = aws_cloudwatch_event_rule.this.name
  arn  = var.target_arn
}
output "rule" { value = aws_cloudwatch_event_rule.this.name }

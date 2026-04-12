variable "log_group" {}
variable "region" { default = "us-east-1" }
variable "retention_days" { default = 14 }
provider "aws" { region = var.region }

resource "aws_cloudwatch_log_group" "this" {
  name              = var.log_group
  retention_in_days = var.retention_days
}
output "arn" { value = aws_cloudwatch_log_group.this.arn }

variable "name" {}
variable "region" { default = "us-east-1" }
variable "definition" {}
provider "aws" { region = var.region }

resource "aws_iam_role" "this" {
  name               = "${var.name}-sfn"
  assume_role_policy = jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Allow", Principal = { Service = "states.amazonaws.com" }, Action = "sts:AssumeRole" }] })
}

resource "aws_sfn_state_machine" "this" {
  name       = var.name
  role_arn   = aws_iam_role.this.arn
  definition = var.definition
}
output "arn" { value = aws_sfn_state_machine.this.arn }

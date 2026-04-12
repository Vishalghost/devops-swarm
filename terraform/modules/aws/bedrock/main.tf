variable "name" {}
variable "region" { default = "us-east-1" }
variable "foundation_model" { default = "anthropic.claude-3-5-sonnet-20241022-v2:0" }
variable "instruction" { default = "You are a helpful DevOps assistant." }
provider "aws" { region = var.region }

resource "aws_iam_role" "agent" {
  name               = "${var.name}-bedrock-agent"
  assume_role_policy = jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Allow", Principal = { Service = "bedrock.amazonaws.com" }, Action = "sts:AssumeRole" }] })
}

resource "aws_bedrockagent_agent" "this" {
  agent_name                  = var.name
  agent_resource_role_arn     = aws_iam_role.agent.arn
  foundation_model            = var.foundation_model
  instruction                 = var.instruction
  idle_session_ttl_in_seconds = 600
}
output "agent_id" { value = aws_bedrockagent_agent.this.agent_id }

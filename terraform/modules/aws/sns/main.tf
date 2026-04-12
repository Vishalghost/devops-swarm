variable "name" {}
variable "region" { default = "us-east-1" }
provider "aws" { region = var.region }

resource "aws_sns_topic" "this" { name = var.name }
output "arn" { value = aws_sns_topic.this.arn }

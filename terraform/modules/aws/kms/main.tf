variable "alias" {}
variable "region" { default = "us-east-1" }
provider "aws" { region = var.region }

resource "aws_kms_key" "this" {
  description         = "swarm-managed ${var.alias}"
  enable_key_rotation = true
}
resource "aws_kms_alias" "this" {
  name          = "alias/${var.alias}"
  target_key_id = aws_kms_key.this.id
}
output "arn" { value = aws_kms_key.this.arn }

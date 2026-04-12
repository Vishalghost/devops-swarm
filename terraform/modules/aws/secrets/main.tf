variable "name" {}
variable "region" { default = "us-east-1" }
variable "secret_value" { sensitive = true }
provider "aws" { region = var.region }

resource "aws_secretsmanager_secret" "this" { name = var.name }
resource "aws_secretsmanager_secret_version" "this" {
  secret_id     = aws_secretsmanager_secret.this.id
  secret_string = var.secret_value
}
output "arn" { value = aws_secretsmanager_secret.this.arn }

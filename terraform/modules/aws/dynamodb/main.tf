variable "name" {}
variable "region" { default = "us-east-1" }
variable "hash_key" { default = "id" }
provider "aws" { region = var.region }

resource "aws_dynamodb_table" "this" {
  name         = var.name
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = var.hash_key
  attribute {
    name = var.hash_key
    type = "S"
  }
  tags = { ManagedBy = "devops-swarm" }
}

output "name" { value = aws_dynamodb_table.this.name }

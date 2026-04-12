variable "name" {}
variable "region" { default = "us-east-1" }
variable "subnet_ids" { type = list(string) }
provider "aws" { region = var.region }

resource "aws_efs_file_system" "this" {
  creation_token = var.name
  tags           = { Name = var.name, ManagedBy = "devops-swarm" }
}

resource "aws_efs_mount_target" "this" {
  for_each       = toset(var.subnet_ids)
  file_system_id = aws_efs_file_system.this.id
  subnet_id      = each.value
}
output "id" { value = aws_efs_file_system.this.id }

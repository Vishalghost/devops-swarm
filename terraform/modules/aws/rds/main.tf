variable "name" {}
variable "region" { default = "us-east-1" }
variable "engine" { default = "postgres" }
variable "instance_class" { default = "db.t3.micro" }
variable "username" { default = "admin" }
variable "subnet_ids" { type = list(string) }
variable "vpc_security_group_ids" {
  type    = list(string)
  default = []
}
variable "kms_key_arn" { default = "" }

provider "aws" { region = var.region }

resource "aws_db_subnet_group" "this" {
  name       = "${var.name}-subnets"
  subnet_ids = var.subnet_ids
}

resource "aws_db_instance" "this" {
  identifier                          = var.name
  engine                              = var.engine
  instance_class                      = var.instance_class
  allocated_storage                   = 20
  username                            = var.username
  manage_master_user_password         = true
  master_user_secret_kms_key_id       = var.kms_key_arn != "" ? var.kms_key_arn : null
  db_subnet_group_name                = aws_db_subnet_group.this.name
  vpc_security_group_ids              = var.vpc_security_group_ids
  storage_encrypted                   = true
  kms_key_id                          = var.kms_key_arn != "" ? var.kms_key_arn : null
  backup_retention_period             = 7
  deletion_protection                 = true
  skip_final_snapshot                 = false
  final_snapshot_identifier           = "${var.name}-final"
  publicly_accessible                 = false
  iam_database_authentication_enabled = true
  copy_tags_to_snapshot               = true
  auto_minor_version_upgrade          = true
  tags                                = { ManagedBy = "devops-swarm" }
}

output "endpoint" { value = aws_db_instance.this.endpoint }
output "secret_arn" { value = aws_db_instance.this.master_user_secret[0].secret_arn }

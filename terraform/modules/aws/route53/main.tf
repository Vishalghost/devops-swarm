variable "zone_name" {}
variable "record_name" {}
variable "record_type" { default = "A" }
variable "target" {}
variable "region" { default = "us-east-1" }
provider "aws" { region = var.region }

data "aws_route53_zone" "this" { name = var.zone_name }

resource "aws_route53_record" "this" {
  zone_id = data.aws_route53_zone.this.zone_id
  name    = var.record_name
  type    = var.record_type
  ttl     = 300
  records = [var.target]
}

output "fqdn" { value = aws_route53_record.this.fqdn }

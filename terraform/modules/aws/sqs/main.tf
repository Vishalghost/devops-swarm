variable "name" {}
variable "region" { default = "us-east-1" }
variable "fifo" { default = false }
provider "aws" { region = var.region }

resource "aws_sqs_queue" "this" {
  name                        = var.fifo ? "${var.name}.fifo" : var.name
  fifo_queue                  = var.fifo
  content_based_deduplication = var.fifo
}

output "url" { value = aws_sqs_queue.this.url }
output "arn" { value = aws_sqs_queue.this.arn }

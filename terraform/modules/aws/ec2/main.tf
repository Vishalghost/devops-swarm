variable "name" { default = "swarm-ec2" }
variable "instance_type" { default = "t3.micro" }
variable "ami" { default = "ami-0c7217cdde317cfec" }
variable "subnet_id" {}
variable "region" { default = "us-east-1" }

provider "aws" { region = var.region }

resource "aws_instance" "this" {
  ami           = var.ami
  instance_type = var.instance_type
  subnet_id     = var.subnet_id
  tags          = { Name = var.name, ManagedBy = "devops-swarm" }
}

output "instance_id" { value = aws_instance.this.id }
output "public_ip" { value = aws_instance.this.public_ip }

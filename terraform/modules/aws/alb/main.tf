variable "name" {}
variable "region" { default = "us-east-1" }
variable "vpc_id" {}
variable "subnet_ids" { type = list(string) }
variable "certificate_arn" { default = "" } # if set, enables HTTPS listener + HTTP→HTTPS redirect
variable "allowed_cidrs" {
  type        = list(string)
  default     = []
  description = "CIDRs allowed to reach the ALB. Empty = deny all; set explicitly."
}

# Safety net: fail fast if operator forgot to scope ingress.
resource "null_resource" "require_cidrs" {
  count = length(var.allowed_cidrs) == 0 ? "set allowed_cidrs explicitly — refusing to create an open-to-world ALB" : 0
}

provider "aws" { region = var.region }

resource "aws_security_group" "this" {
  name   = "${var.name}-sg"
  vpc_id = var.vpc_id

  ingress {
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = var.allowed_cidrs
  }
  # Port 80 ingress only to support the redirect; traffic is 301'd to 443.
  ingress {
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = var.allowed_cidrs
  }
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "aws_lb" "this" {
  name                       = var.name
  load_balancer_type         = "application"
  subnets                    = var.subnet_ids
  security_groups            = [aws_security_group.this.id]
  drop_invalid_header_fields = true
  enable_deletion_protection = true
}

resource "aws_lb_target_group" "this" {
  name        = "${var.name}-tg"
  port        = 443
  protocol    = "HTTPS"
  vpc_id      = var.vpc_id
  target_type = "ip"
  health_check {
    protocol = "HTTPS"
    matcher  = "200-399"
    path     = "/"
  }
}

resource "aws_lb_listener" "redirect" {
  load_balancer_arn = aws_lb.this.arn
  port              = 80
  protocol          = "HTTP"
  default_action {
    type = "redirect"
    redirect {
      port        = "443"
      protocol    = "HTTPS"
      status_code = "HTTP_301"
    }
  }
}

resource "aws_lb_listener" "https" {
  count             = var.certificate_arn != "" ? 1 : 0
  load_balancer_arn = aws_lb.this.arn
  port              = 443
  protocol          = "HTTPS"
  ssl_policy        = "ELBSecurityPolicy-TLS13-1-2-2021-06"
  certificate_arn   = var.certificate_arn
  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.this.arn
  }
}

output "dns" { value = aws_lb.this.dns_name }
output "tg_arn" { value = aws_lb_target_group.this.arn }

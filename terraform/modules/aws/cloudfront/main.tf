variable "origin_domain" {}
variable "region" { default = "us-east-1" }
variable "web_acl_id" { default = "" }
variable "logging_bucket" { default = "" }
variable "certificate_arn" { default = "" }
variable "aliases" {
  type    = list(string)
  default = []
}

provider "aws" { region = var.region }

resource "aws_cloudfront_distribution" "this" {
  enabled                  = true
  is_ipv6_enabled          = true
  web_acl_id               = var.web_acl_id != "" ? var.web_acl_id : null
  aliases                  = var.aliases
  minimum_protocol_version = "TLSv1.2_2021"

  origin {
    domain_name = var.origin_domain
    origin_id   = "primary"
    custom_origin_config {
      http_port              = 80
      https_port             = 443
      origin_protocol_policy = "https-only"
      origin_ssl_protocols   = ["TLSv1.2"]
    }
  }

  default_cache_behavior {
    allowed_methods        = ["GET", "HEAD"]
    cached_methods         = ["GET", "HEAD"]
    target_origin_id       = "primary"
    viewer_protocol_policy = "redirect-to-https"
    forwarded_values {
      query_string = true
      cookies {
        forward = "none"
      }
    }
  }

  dynamic "logging_config" {
    for_each = var.logging_bucket != "" ? [1] : []
    content {
      bucket          = "${var.logging_bucket}.s3.amazonaws.com"
      include_cookies = false
      prefix          = "cloudfront/"
    }
  }

  restrictions {
    geo_restriction {
      restriction_type = "none"
    }
  }

  viewer_certificate {
    cloudfront_default_certificate = var.certificate_arn == ""
    acm_certificate_arn            = var.certificate_arn != "" ? var.certificate_arn : null
    ssl_support_method             = var.certificate_arn != "" ? "sni-only" : null
    minimum_protocol_version       = var.certificate_arn != "" ? "TLSv1.2_2021" : null
  }
}

output "domain" { value = aws_cloudfront_distribution.this.domain_name }

variable "name" {}
variable "region" { default = "us-east-1" }
variable "runtime" { default = "python3.12" }
variable "handler" { default = "index.handler" }
variable "source_file" { default = "" }
variable "image_uri" { default = "" }
variable "env" {
  type    = map(string)
  default = {}
}
variable "authorization_type" { default = "AWS_IAM" } # NONE only by explicit opt-in
variable "kms_key_arn" { default = "" }

provider "aws" { region = var.region }

resource "aws_iam_role" "this" {
  name               = "${var.name}-role"
  assume_role_policy = jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Allow", Principal = { Service = "lambda.amazonaws.com" }, Action = "sts:AssumeRole" }] })
}

resource "aws_iam_role_policy_attachment" "basic" {
  role       = aws_iam_role.this.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

data "archive_file" "zip" {
  count       = var.source_file != "" ? 1 : 0
  type        = "zip"
  source_file = var.source_file
  output_path = "${path.module}/${var.name}.zip"
}

resource "aws_lambda_function" "this" {
  function_name = var.name
  role          = aws_iam_role.this.arn
  package_type  = var.image_uri != "" ? "Image" : "Zip"
  image_uri     = var.image_uri != "" ? var.image_uri : null
  filename      = var.source_file != "" ? data.archive_file.zip[0].output_path : null
  runtime       = var.image_uri == "" ? var.runtime : null
  handler       = var.image_uri == "" ? var.handler : null
  kms_key_arn   = var.kms_key_arn != "" ? var.kms_key_arn : null
  tracing_config {
    mode = "Active"
  }
  environment {
    variables = var.env
  }
}

resource "aws_lambda_function_url" "this" {
  function_name      = aws_lambda_function.this.function_name
  authorization_type = var.authorization_type
}

output "arn" { value = aws_lambda_function.this.arn }
output "url" { value = aws_lambda_function_url.this.function_url }

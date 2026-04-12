variable "name" {}
variable "region" { default = "us-east-1" }
variable "image_uri" {}
variable "model_data_url" { default = "" }
variable "instance_type" { default = "ml.t2.medium" }
provider "aws" { region = var.region }

resource "aws_iam_role" "this" {
  name               = "${var.name}-sm"
  assume_role_policy = jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Allow", Principal = { Service = "sagemaker.amazonaws.com" }, Action = "sts:AssumeRole" }] })
}
resource "aws_iam_role_policy_attachment" "full" {
  role       = aws_iam_role.this.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonSageMakerFullAccess"
}

resource "aws_sagemaker_model" "this" {
  name               = var.name
  execution_role_arn = aws_iam_role.this.arn
  primary_container {
    image          = var.image_uri
    model_data_url = var.model_data_url != "" ? var.model_data_url : null
  }
}

resource "aws_sagemaker_endpoint_configuration" "this" {
  name = "${var.name}-cfg"
  production_variants {
    variant_name           = "v1"
    model_name             = aws_sagemaker_model.this.name
    initial_instance_count = 1
    instance_type          = var.instance_type
  }
}

resource "aws_sagemaker_endpoint" "this" {
  name                 = var.name
  endpoint_config_name = aws_sagemaker_endpoint_configuration.this.name
}
output "endpoint" { value = aws_sagemaker_endpoint.this.name }

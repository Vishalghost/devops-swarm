variable "name" {}
variable "region" { default = "us-east-1" }
variable "source_location" {}
variable "buildspec" { default = "buildspec.yml" }
variable "ecr_repos" {
  type    = list(string)
  default = []
}
variable "s3_buckets" {
  type    = list(string)
  default = []
}

provider "aws" { region = var.region }

data "aws_caller_identity" "current" {}

resource "aws_iam_role" "this" {
  name               = "${var.name}-cb-role"
  assume_role_policy = jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Allow", Principal = { Service = "codebuild.amazonaws.com" }, Action = "sts:AssumeRole" }] })
}

# Scoped policy — NOT AdministratorAccess. Lets CodeBuild log, pull from ECR,
# and access the explicitly-listed buckets.
resource "aws_iam_role_policy" "this" {
  role = aws_iam_role.this.name
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"]
        Resource = "arn:aws:logs:${var.region}:${data.aws_caller_identity.current.account_id}:log-group:/aws/codebuild/${var.name}*"
      },
      {
        Effect   = "Allow"
        Action   = ["ecr:GetAuthorizationToken"]
        Resource = "*"
      },
      length(var.ecr_repos) > 0 ? {
        Effect = "Allow"
        Action = ["ecr:BatchCheckLayerAvailability", "ecr:GetDownloadUrlForLayer", "ecr:BatchGetImage",
        "ecr:InitiateLayerUpload", "ecr:UploadLayerPart", "ecr:CompleteLayerUpload", "ecr:PutImage"]
        Resource = [for r in var.ecr_repos : "arn:aws:ecr:${var.region}:${data.aws_caller_identity.current.account_id}:repository/${r}"]
      } : null,
      length(var.s3_buckets) > 0 ? {
        Effect = "Allow"
        Action = ["s3:GetObject", "s3:PutObject", "s3:ListBucket"]
        Resource = concat(
          [for b in var.s3_buckets : "arn:aws:s3:::${b}"],
          [for b in var.s3_buckets : "arn:aws:s3:::${b}/*"]
        )
      } : null,
    ]
  })
}

resource "aws_codebuild_project" "this" {
  name         = var.name
  service_role = aws_iam_role.this.arn
  artifacts {
    type = "NO_ARTIFACTS"
  }
  environment {
    compute_type = "BUILD_GENERAL1_SMALL"
    image        = "aws/codebuild/standard:7.0"
    type         = "LINUX_CONTAINER"
  }
  source {
    type      = "GITHUB"
    location  = var.source_location
    buildspec = var.buildspec
  }
}

output "name" { value = aws_codebuild_project.this.name }

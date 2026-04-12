# Module template

Each subfolder is a self-contained Terraform module. Pattern:
- `main.tf` with `variable`, resource, `output` blocks
- Always tag `ManagedBy = "devops-swarm"`
- Providers declared locally so agents can run modules independently

Stubs to fill in (same pattern as vpc/ec2/s3/iam):
ecs, eks, lambda, rds, dynamodb, alb, route53, cloudfront, sqs, sns,
secrets, kms, apigateway, ecr, cloudwatch, codebuild

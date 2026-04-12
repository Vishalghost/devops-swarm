# Meta: deploy the swarm itself onto AWS ECS Fargate with RDS-backed Redis-alternative (Elasticache).
# Minimal — production should layer WAF, Route53, ACM, VPC endpoints.

variable "name"           { default = "devops-swarm" }
variable "region"         { default = "us-east-1" }
variable "subnet_ids"     { type = list(string) }
variable "vpc_id"         {}
variable "orchestrator_image" {}
variable "executor_image"     {}
variable "control_image"      {}

terraform {
  required_providers { aws = { source = "hashicorp/aws", version = "~> 5.0" } }
}

provider "aws" { region = var.region }

resource "aws_ecs_cluster" "swarm" { name = var.name }

resource "aws_elasticache_cluster" "redis" {
  cluster_id           = "${var.name}-redis"
  engine               = "redis"
  node_type            = "cache.t4g.micro"
  num_cache_nodes      = 1
  parameter_group_name = "default.redis7"
  port                 = 6379
  subnet_group_name    = aws_elasticache_subnet_group.this.name
}

resource "aws_elasticache_subnet_group" "this" {
  name       = "${var.name}-cache"
  subnet_ids = var.subnet_ids
}

resource "aws_cloudwatch_log_group" "swarm" {
  name              = "/ecs/${var.name}"
  retention_in_days = 30
}

# Task defs for orchestrator, executor, control — abbreviated; repeat pattern per service.
resource "aws_ecs_task_definition" "orchestrator" {
  family                   = "${var.name}-orchestrator"
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = "512"
  memory                   = "1024"
  container_definitions = jsonencode([{
    name  = "orchestrator"
    image = var.orchestrator_image
    environment = [
      { name = "SWARM_REDIS_URL", value = "redis://${aws_elasticache_cluster.redis.cache_nodes[0].address}:6379/0" },
      { name = "EXECUTOR_URL",    value = "http://${aws_lb.internal.dns_name}:50051" },
    ]
    logConfiguration = {
      logDriver = "awslogs"
      options = {
        awslogs-group         = aws_cloudwatch_log_group.swarm.name
        awslogs-region        = var.region
        awslogs-stream-prefix = "orch"
      }
    }
  }])
}

resource "aws_lb" "internal" {
  name               = "${var.name}-alb"
  internal           = true
  load_balancer_type = "application"
  subnets            = var.subnet_ids
}

output "cluster" { value = aws_ecs_cluster.swarm.name }
output "redis"   { value = aws_elasticache_cluster.redis.cache_nodes[0].address }

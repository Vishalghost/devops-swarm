variable "name" {}
variable "project" {}

provider "google" {
  project = var.project
}

resource "google_pubsub_topic" "this" {
  name = var.name
}

resource "google_pubsub_subscription" "this" {
  name  = "${var.name}-sub"
  topic = google_pubsub_topic.this.name
}

output "topic" { value = google_pubsub_topic.this.name }
output "subscription" { value = google_pubsub_subscription.this.name }

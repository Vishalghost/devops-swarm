variable "name" {}
variable "location" { default = "eastus" }
variable "resource_group" {}
variable "queue_name" { default = "default" }

provider "azurerm" {
  features {}
}

resource "azurerm_servicebus_namespace" "this" {
  name                = var.name
  location            = var.location
  resource_group_name = var.resource_group
  sku                 = "Standard"
}

resource "azurerm_servicebus_queue" "this" {
  name         = var.queue_name
  namespace_id = azurerm_servicebus_namespace.this.id
}

output "namespace" { value = azurerm_servicebus_namespace.this.name }
output "queue" { value = azurerm_servicebus_queue.this.name }

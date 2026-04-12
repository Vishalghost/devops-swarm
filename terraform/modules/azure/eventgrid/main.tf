variable "name" {}
variable "location" { default = "eastus" }
variable "resource_group" {}

provider "azurerm" {
  features {}
}

resource "azurerm_eventgrid_topic" "this" {
  name                = var.name
  location            = var.location
  resource_group_name = var.resource_group
}

output "endpoint" { value = azurerm_eventgrid_topic.this.endpoint }

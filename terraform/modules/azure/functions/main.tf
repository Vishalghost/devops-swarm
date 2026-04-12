variable "name" {}
variable "location" { default = "eastus" }
variable "resource_group" {}
variable "runtime" { default = "python" }

provider "azurerm" {
  features {}
}

resource "azurerm_storage_account" "this" {
  name                     = replace("${var.name}sa", "-", "")
  resource_group_name      = var.resource_group
  location                 = var.location
  account_tier             = "Standard"
  account_replication_type = "LRS"
}

resource "azurerm_service_plan" "this" {
  name                = "${var.name}-plan"
  resource_group_name = var.resource_group
  location            = var.location
  os_type             = "Linux"
  sku_name            = "Y1"
}

resource "azurerm_linux_function_app" "this" {
  name                       = var.name
  resource_group_name        = var.resource_group
  location                   = var.location
  storage_account_name       = azurerm_storage_account.this.name
  storage_account_access_key = azurerm_storage_account.this.primary_access_key
  service_plan_id            = azurerm_service_plan.this.id
  https_only                 = true
  identity {
    type = "SystemAssigned"
  }
  site_config {
    minimum_tls_version = "1.2"
    ftps_state          = "Disabled"
    http2_enabled       = true
    application_stack {
      python_version = "3.11"
    }
  }
  auth_settings_v2 {
    auth_enabled           = true
    require_authentication = true
    default_provider       = "AzureActiveDirectory"
    unauthenticated_action = "Return401"
  }
}

output "hostname" { value = azurerm_linux_function_app.this.default_hostname }

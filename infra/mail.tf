# SES eu-north-1 : liens de connexion seulement, envoyés aux seules adresses autorisées.
# Le compte est déjà sorti du bac à sable pour flair (accès de production par compte et par région).

locals {
  mail_from = "mail.${var.domain}"
}

resource "aws_sesv2_configuration_set" "main" {
  configuration_set_name = "piano2score"
  reputation_options {
    reputation_metrics_enabled = true
  }
  sending_options {
    sending_enabled = true
  }
}

resource "aws_sesv2_email_identity" "main" {
  email_identity         = var.domain
  configuration_set_name = aws_sesv2_configuration_set.main.configuration_set_name
}

resource "aws_sesv2_email_identity_mail_from_attributes" "main" {
  email_identity         = aws_sesv2_email_identity.main.email_identity
  mail_from_domain       = local.mail_from
  behavior_on_mx_failure = "USE_DEFAULT_VALUE"
}

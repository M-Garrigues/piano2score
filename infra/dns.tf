# Sous-domaine piano2score.optrail.eu chez Cloudflare (proxy désactivé : CloudFront fait TLS et CDN).
# L'apex et les enregistrements d'Optrail ne sont pas touchés.

resource "aws_acm_certificate" "site" {
  provider          = aws.us_east_1
  domain_name       = var.domain
  validation_method = "DNS"
  lifecycle {
    create_before_destroy = true
  }
}

resource "cloudflare_dns_record" "acm" {
  for_each = {
    for o in aws_acm_certificate.site.domain_validation_options : o.domain_name => o
  }
  zone_id = var.cloudflare_zone_id
  name    = trimsuffix(each.value.resource_record_name, ".")
  type    = each.value.resource_record_type
  content = trimsuffix(each.value.resource_record_value, ".")
  ttl     = 1
  proxied = false
}

resource "aws_acm_certificate_validation" "site" {
  provider                = aws.us_east_1
  certificate_arn         = aws_acm_certificate.site.arn
  validation_record_fqdns = [for r in cloudflare_dns_record.acm : r.name]
}

resource "cloudflare_dns_record" "site" {
  zone_id = var.cloudflare_zone_id
  name    = var.domain
  type    = "CNAME"
  content = aws_cloudfront_distribution.main.domain_name
  ttl     = 1
  proxied = false
}

# --- Mail (SES, mode email seulement) : Easy DKIM, MAIL FROM ; DMARC toujours ----------------

resource "cloudflare_dns_record" "dkim" {
  count   = local.email_mode ? 3 : 0 # Easy DKIM : toujours 3 jetons
  zone_id = var.cloudflare_zone_id
  name    = "${aws_sesv2_email_identity.main[0].dkim_signing_attributes[0].tokens[count.index]}._domainkey.${var.domain}"
  type    = "CNAME"
  content = "${aws_sesv2_email_identity.main[0].dkim_signing_attributes[0].tokens[count.index]}.dkim.amazonses.com"
  ttl     = 1
  proxied = false
}

resource "cloudflare_dns_record" "mail_from_mx" {
  count    = local.email_mode ? 1 : 0
  zone_id  = var.cloudflare_zone_id
  name     = local.mail_from
  type     = "MX"
  content  = "feedback-smtp.eu-north-1.amazonses.com"
  priority = 10
  ttl      = 1
}

resource "cloudflare_dns_record" "mail_from_spf" {
  count   = local.email_mode ? 1 : 0
  zone_id = var.cloudflare_zone_id
  name    = local.mail_from
  type    = "TXT"
  content = "\"v=spf1 include:amazonses.com ~all\""
  ttl     = 1
}

resource "cloudflare_dns_record" "dmarc" {
  zone_id = var.cloudflare_zone_id
  name    = "_dmarc.${var.domain}"
  type    = "TXT"
  # quarantine + DKIM strict : un faux mail au nom de piano2score finit en spam. Gardé en mode open (aucun
  # envoi légitime). Sans risque en mode email : SES n'envoie rien tant que le domaine n'est pas vérifié par DKIM.
  content = "\"v=DMARC1; p=quarantine; adkim=s;\""
  ttl     = 1
}

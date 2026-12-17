# 3 alarmes (0,10 $/mois chacune au-delà des 10 gratuites, déjà prises par Optrail et flair).

resource "aws_sns_topic" "alerts" {
  name = "piano2score-alerts"
}

resource "aws_sns_topic_subscription" "alerts" {
  topic_arn = aws_sns_topic.alerts.arn
  protocol  = "email"
  endpoint  = var.alert_email # confirmer le mail d'abonnement après le premier apply
}

# API : 500 (journal "error"), échec d'envoi SES ("mail_failed", mode email seulement), worker tué sans rien écrire
# (délai ou mémoire, constaté à la lecture : "job_lost").
resource "aws_cloudwatch_log_metric_filter" "api_failures" {
  name           = "piano2score-api-failures"
  log_group_name = aws_cloudwatch_log_group.api.name
  pattern        = "{ ($.msg = \"error\") || ($.msg = \"mail_failed\") || ($.msg = \"job_lost\") }"
  metric_transformation {
    name      = "api_failures"
    namespace = "Piano2score"
    value     = "1"
  }
}

resource "aws_cloudwatch_metric_alarm" "api_failures" {
  alarm_name          = "piano2score-api-failures"
  namespace           = "Piano2score"
  metric_name         = "api_failures"
  statistic           = "Sum"
  period              = 3600
  evaluation_periods  = 1
  threshold           = 0
  comparison_operator = "GreaterThanThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = [aws_sns_topic.alerts.arn]
}

# Worker : échec interne ou délai dépassé (les refus attendus, trop long ou illisible, ne comptent pas).
resource "aws_cloudwatch_log_metric_filter" "worker_failures" {
  name           = "piano2score-worker-failures"
  log_group_name = aws_cloudwatch_log_group.worker.name
  pattern        = "{ ($.msg = \"job_failed\") && (($.error = \"internal\") || ($.error = \"timeout\")) }"
  metric_transformation {
    name      = "worker_failures"
    namespace = "Piano2score"
    value     = "1"
  }
}

resource "aws_cloudwatch_metric_alarm" "worker_failures" {
  alarm_name          = "piano2score-worker-failures"
  namespace           = "Piano2score"
  metric_name         = "worker_failures"
  statistic           = "Sum"
  period              = 3600
  evaluation_periods  = 1
  threshold           = 0
  comparison_operator = "GreaterThanThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = [aws_sns_topic.alerts.arn]
}

# Garde-fou de facture : plus de 3 h de calcul du worker sur 24 h (≈ 0,7 $ à 5 Go ; le plafond
# global de tâches borne déjà à ≈ 40 × 10 min).
resource "aws_cloudwatch_metric_alarm" "worker_usage" {
  alarm_name          = "piano2score-worker-usage"
  namespace           = "AWS/Lambda"
  metric_name         = "Duration"
  dimensions          = { FunctionName = aws_lambda_function.worker.function_name }
  statistic           = "Sum"
  period              = 86400
  evaluation_periods  = 1
  threshold           = 3 * 3600 * 1000
  comparison_operator = "GreaterThanThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = [aws_sns_topic.alerts.arn]
}

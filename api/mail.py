"""Mail de connexion (SES eu-north-1, comme flair). MAIL_MODE=log : affiché au lieu d'être envoyé."""
from __future__ import annotations

import html
import json
import os
from email.message import EmailMessage
from email.utils import formataddr

import boto3


def send_login(to: str, token: str) -> None:
    link = os.environ["PUBLIC_URL"].rstrip("/") + "/connexion?t=" + token
    msg = EmailMessage()
    msg["From"] = formataddr(("piano2score", os.environ.get("MAIL_FROM", "noreply@piano2score.optrail.eu")))
    msg["To"] = to
    msg["Subject"] = "Ton lien de connexion à piano2score"
    msg.set_content(f"Pour te connecter à piano2score, ouvre ce lien dans les 15 minutes :\n{link}\n\n"
                    "Tu n'as rien demandé ? Ignore ce mail.")
    msg.add_alternative(
        '<div style="font-family:Georgia,serif;background:#F7F3EA;color:#1A1A1A;padding:24px">'
        '<div style="max-width:520px;margin:auto"><p style="font-size:24px;margin:0 0 16px">piano2score</p>'
        '<p>Ce lien est valable 15 minutes et ne sert qu\'une fois.</p>'
        f'<p style="margin:24px 0"><a href="{html.escape(link)}" style="background:#1F4E79;color:#fff;'
        'padding:12px 20px;border-radius:6px;text-decoration:none">Me connecter</a></p>'
        '<p style="font-size:13px;color:#5E5A52">Tu n\'as rien demandé ? Ignore ce mail.</p></div></div>',
        subtype="html")
    if os.environ.get("MAIL_MODE") == "log":
        print(f"--- MAIL à {to} : lien de connexion\n{link}\n---", flush=True)
        return
    kw = {"Destination": {"ToAddresses": [to]}, "Content": {"Raw": {"Data": msg.as_bytes()}}}
    if os.environ.get("SES_CONFIGURATION_SET"):
        kw["ConfigurationSetName"] = os.environ["SES_CONFIGURATION_SET"]
    try:
        boto3.client("sesv2", region_name=os.environ.get("AWS_REGION", "eu-north-1")).send_email(**kw)
    except Exception:
        print(json.dumps({"msg": "mail_failed"}))  # filtre de métrique → alarme
        raise

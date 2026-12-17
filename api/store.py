"""Accès DynamoDB. Table unique `piano2score` (pk, sk, ttl), à la demande, sans index secondaire.

USER#<uid>  -          {email, created}            compte (mode email : créé au premier lien de connexion)
USER#<uid>  JOB#<id>   {status, title, …, ttl}     tâche (uid : compte ou jeton anonyme du mode open)
LOGIN#<h>   -          {email, expires, ttl}       lien de connexion à usage unique
RATE#<clé>  -          {c, ttl}                    compteurs (connexions ; tâches par jour : par uid, par IP hachée, global)
"""
from __future__ import annotations

import os
from decimal import Decimal
from functools import lru_cache

import boto3
from boto3.dynamodb.conditions import Attr, Key
from botocore.exceptions import ClientError


@lru_cache(maxsize=1)
def _resource():
    return boto3.resource("dynamodb", region_name=os.environ.get("AWS_REGION", "eu-north-1"))


def table():
    return _resource().Table(os.environ.get("TABLE", "piano2score"))


def reset() -> None:
    """Tests : oublier la connexion (nouveau mock)."""
    _resource.cache_clear()


def plain(v):
    """Decimal → int/float, récursivement."""
    if isinstance(v, Decimal):
        return int(v) if v == v.to_integral_value() else float(v)
    if isinstance(v, list):
        return [plain(x) for x in v]
    if isinstance(v, dict):
        return {k: plain(x) for k, x in v.items()}
    return v


def _failed(e: ClientError) -> bool:
    return e.response["Error"]["Code"] == "ConditionalCheckFailedException"


# --- Comptes et connexion ---------------------------------------------------------------------

def get_user(uid: str) -> dict | None:
    r = table().get_item(Key={"pk": f"USER#{uid}", "sk": "-"})
    return {**plain(r["Item"]), "uid": uid} if "Item" in r else None


def put_user(uid: str, email: str, created: str) -> None:
    """Crée le compte ou met à jour l'adresse d'envoi (la date de création est gardée)."""
    table().update_item(Key={"pk": f"USER#{uid}", "sk": "-"},
                        UpdateExpression="SET email = :e, created = if_not_exists(created, :c)",
                        ExpressionAttributeValues={":e": email, ":c": created})


def put_login(token_hash: str, email: str, expires: int) -> None:
    table().put_item(Item={"pk": f"LOGIN#{token_hash}", "sk": "-", "email": email, "expires": expires,
                           "ttl": expires + 86400})


def take_login(token_hash: str) -> dict | None:
    try:
        r = table().delete_item(Key={"pk": f"LOGIN#{token_hash}", "sk": "-"}, ReturnValues="ALL_OLD",
                                ConditionExpression="attribute_exists(pk)")
    except ClientError as e:
        if _failed(e):
            return None
        raise
    return plain(r.get("Attributes")) if r.get("Attributes") else None


def hit(key: str, limit: int, ttl: int) -> bool:
    """Compte une tentative ; False si le plafond de la fenêtre est atteint."""
    try:
        table().update_item(
            Key={"pk": f"RATE#{key}", "sk": "-"},
            UpdateExpression="ADD c :one SET #t = :ttl",
            ConditionExpression=Attr("c").not_exists() | Attr("c").lt(limit),
            ExpressionAttributeNames={"#t": "ttl"},
            ExpressionAttributeValues={":one": 1, ":ttl": ttl},
        )
        return True
    except ClientError as e:
        if _failed(e):
            return False
        raise


def unhit(key: str) -> None:
    """Rend une unité (tâche refusée après coup : fichier jamais envoyé)."""
    try:
        table().update_item(Key={"pk": f"RATE#{key}", "sk": "-"}, UpdateExpression="ADD c :m",
                            ConditionExpression=Attr("c").gt(0), ExpressionAttributeValues={":m": -1})
    except ClientError as e:
        if not _failed(e):
            raise


# --- Tâches -----------------------------------------------------------------------------------

def put_job(uid: str, job: dict) -> None:
    table().put_item(Item={"pk": f"USER#{uid}", "sk": f"JOB#{job['id']}", **job})


def get_job(uid: str, jid: str) -> dict | None:
    r = table().get_item(Key={"pk": f"USER#{uid}", "sk": f"JOB#{jid}"}, ConsistentRead=True)
    return plain(r["Item"]) if "Item" in r else None


def list_jobs(uid: str, limit: int = 20) -> list[dict]:
    r = table().query(KeyConditionExpression=Key("pk").eq(f"USER#{uid}") & Key("sk").begins_with("JOB#"),
                      ScanIndexForward=False, Limit=limit)
    return [plain(i) for i in r["Items"]]


def set_status(uid: str, jid: str, status: str, expect: str | tuple[str, ...], **fields) -> bool:
    """Transition d'état conditionnelle : False si la tâche n'est plus dans l'état attendu."""
    expect = (expect,) if isinstance(expect, str) else expect
    names = {"#s": "status", **{f"#f{i}": k for i, k in enumerate(fields)}}
    values = {":s": status, **{f":v{i}": v for i, v in enumerate(fields.values())},
              **{f":e{i}": e for i, e in enumerate(expect)}}
    sets = ", ".join(["#s = :s"] + [f"#f{i} = :v{i}" for i in range(len(fields))])
    cond = " OR ".join(f"#s = :e{i}" for i in range(len(expect)))
    try:
        table().update_item(Key={"pk": f"USER#{uid}", "sk": f"JOB#{jid}"}, UpdateExpression=f"SET {sets}",
                            ConditionExpression=f"attribute_exists(pk) AND ({cond})",
                            ExpressionAttributeNames=names, ExpressionAttributeValues=values)
        return True
    except ClientError as e:
        if _failed(e):
            return False
        raise


def delete_job(uid: str, jid: str) -> None:
    table().delete_item(Key={"pk": f"USER#{uid}", "sk": f"JOB#{jid}"})

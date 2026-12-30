"""Resolución de plazos del ensayo. El origen siempre procede del servidor."""
import calendar
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from fastapi import HTTPException


def resolve(origin, expression, zone, local=None):
    tz = ZoneInfo(zone)
    base = origin.astimezone(tz)
    text = expression.strip().casefold()
    if local is not None:
        result = local.replace(tzinfo=tz)
        if result.astimezone(timezone.utc).astimezone(tz).replace(tzinfo=None) != local:
            raise HTTPException(422, "La hora no existe en esa zona.")
    elif text in ("en dos minutos", "en 2 minutos"):
        result = origin + timedelta(seconds=120)
    elif text in ("en un mes", "en un año"):
        offset = 1 if text.endswith("mes") else 12
        year, month = divmod(base.year * 12 + base.month - 1 + offset, 12)
        result = base.replace(year=year, month=month+1,
                              day=min(base.day, calendar.monthrange(year, month+1)[1]))
    else:
        raise HTTPException(422, "¿Qué día y a qué hora quieres retomarlo?")
    return result.astimezone(timezone.utc)


def ical(task, base, now):
    def utc(value):
        return value.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//ALL//Contacto Digital//ES",
             "BEGIN:VEVENT", f"UID:{task['id']}@all.local", f"SEQUENCE:{task['revision']}",
             "DTSTAMP:"+utc(now), "DTSTART:"+utc(task["due"]), "DURATION:PT15M",
             "SUMMARY:Retomar conversación con ActivaQR",
             f"URL:{base}/#volver={task['reference']}", "END:VEVENT", "END:VCALENDAR"]
    # Pliegue por octetos sin partir caracteres UTF-8.
    out = bytearray()
    for line in lines:
        size = 0
        for char in line:
            data = char.encode()
            if size + len(data) > 75:
                out.extend(b"\r\n ")
                size = 1
            out.extend(data)
            size += len(data)
        out.extend(b"\r\n")
    return bytes(out)

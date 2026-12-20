#!/bin/bash
# Morning HTML summary of last night's vzdump / PBS jobs.
# Run on prox1. Per-guest Proxmox mail stays off; this is the one message.
set -u

LOOKBACK_HOURS="${LOOKBACK_HOURS:-18}"
TO="${BACKUP_SUMMARY_TO:-notifications@cloudigan.com}"
FROM="${BACKUP_SUMMARY_FROM:-notifications@cloudigan.com}"
OUT="/var/log/backup-summary-$(date +%F).html"

python3 - "$LOOKBACK_HOURS" "$TO" "$FROM" "$OUT" <<'PY'
import html, json, smtplib, subprocess, sys, time
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

hours, to, frm, out = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
since = int(time.time()) - int(hours) * 3600

def pvesh(path, *extra):
    raw = subprocess.check_output(["pvesh", "get", path, "--output-format", "json", *extra], text=True)
    return json.loads(raw)

tasks = []
seen = set()
for node in ("prox1", "prox2", "prox3"):
    try:
        rows = pvesh(f"/nodes/{node}/tasks", "--limit", "1000")
    except Exception:
        continue
    for row in rows:
        if row.get("type") not in ("vzdump", "backup"):
            continue
        start = int(row.get("starttime") or 0)
        if start < since:
            continue
        vmid = str(row.get("id") or row.get("vmid") or "")
        if not vmid.isdigit():
            continue
        upid = row.get("upid") or ""
        if upid in seen:
            continue
        seen.add(upid)
        tasks.append({
            "node": node,
            "vmid": vmid,
            "status": row.get("status") or "",
            "start": start,
            "upid": upid,
        })

# PBS datastore is the success record. Node task logs rotate and miss older guests.
ok_map = {}
try:
    for row in pvesh("/nodes/prox1/storage/pbs/content"):
        vmid = str(row.get("vmid") or "")
        ctime = int(row.get("ctime") or 0)
        if not vmid.isdigit() or ctime < since:
            continue
        prev = ok_map.get(vmid)
        if prev is None or ctime >= prev["start"]:
            ok_map[vmid] = {"node": "pbs", "vmid": vmid, "status": "OK", "start": ctime, "upid": row.get("volid") or ""}
except Exception:
    pass

latest = {}
for t in tasks:
    prev = latest.get(t["vmid"])
    if prev is None or t["start"] >= prev["start"]:
        latest[t["vmid"]] = t

ok, fail, other = [], [], []
seen_vmids = set(ok_map) | set(latest)
for vmid in sorted(seen_vmids, key=lambda x: int(x)):
    task = latest.get(vmid)
    snap = ok_map.get(vmid)
    if task and (task["status"] or "").upper() not in ("OK",):
        if (task["status"] or "") in ("", "running", "RUNNING"):
            other.append(task)
        elif snap and snap["start"] >= task["start"]:
            ok.append(snap)
        else:
            fail.append(task)
    elif snap:
        ok.append(snap)
    elif task and task["status"] == "OK":
        ok.append(task)

def rows(items):
    if not items:
        return "<tr><td colspan='4'>None</td></tr>"
    out = []
    for t in items:
        when = time.strftime("%Y-%m-%d %H:%M", time.localtime(t["start"])) if t["start"] else ""
        color = "#1b5e20" if t["status"] == "OK" else "#b71c1c"
        out.append(
            "<tr>"
            f"<td>{html.escape(t['vmid'])}</td>"
            f"<td>{html.escape(t['node'])}</td>"
            f"<td style='color:{color}'>{html.escape(t['status'] or 'unknown')}</td>"
            f"<td>{html.escape(when)}</td>"
            "</tr>"
        )
    return "".join(out)

subject = f"Backup summary: {len(ok)} ok, {len(fail)} failed, {len(other)} other"
html_body = f"""<!DOCTYPE html>
<html><body style="font-family:Arial,sans-serif;color:#222;max-width:760px">
  <h2>{html.escape(subject)}</h2>
  <p style="color:#555">PBS / vzdump jobs from the last {html.escape(hours)} hours. One summary instead of one email per guest.</p>
  <table cellpadding="8" style="border-collapse:collapse;margin:12px 0">
    <tr>
      <td style="background:#e8f5e9"><b>{len(ok)}</b><br>succeeded</td>
      <td style="background:#fdecea"><b>{len(fail)}</b><br>failed</td>
      <td style="background:#fff8e1"><b>{len(other)}</b><br>running / unknown</td>
    </tr>
  </table>
  <h3 style="color:#b71c1c">Failed</h3>
  <table border="1" cellpadding="6" style="border-collapse:collapse;width:100%">
    <tr><th>Guest</th><th>Node</th><th>Status</th><th>Started</th></tr>
    {rows(fail)}
  </table>
  <h3 style="color:#e65100">Still running or unknown</h3>
  <table border="1" cellpadding="6" style="border-collapse:collapse;width:100%">
    <tr><th>Guest</th><th>Node</th><th>Status</th><th>Started</th></tr>
    {rows(other)}
  </table>
  <h3 style="color:#1b5e20">Succeeded</h3>
  <table border="1" cellpadding="6" style="border-collapse:collapse;width:100%">
    <tr><th>Guest</th><th>Node</th><th>Status</th><th>Started</th></tr>
    {rows(ok)}
  </table>
</body></html>
"""
text = (
    f"{subject}\n"
    f"Failed: {', '.join(t['vmid'] + ' ' + t['status'] for t in fail) or 'none'}\n"
    f"Succeeded: {len(ok)}\n"
)
open(out, "w").write(html_body)
msg = MIMEMultipart("alternative")
msg["Subject"] = subject
msg["From"] = frm
msg["To"] = to
msg.attach(MIMEText(text, "plain", "utf-8"))
msg.attach(MIMEText(html_body, "html", "utf-8"))
with smtplib.SMTP("127.0.0.1", 2525, timeout=20) as smtp:
    smtp.sendmail(frm, [to], msg.as_string())
print(subject)
PY

#!/usr/bin/env node
/**
 * Alertmanager email relay.
 * Accepts SMTP on localhost:2525 and posts to Cloudigan Mail.
 * MAIL_API_KEY comes from the systemd EnvironmentFile, not this script.
 */

const { SMTPServer } = require('smtp-server');
const { simpleParser } = require('mailparser');

const key = process.env.MAIL_API_KEY;
const url = process.env.MAIL_URL || 'https://mail.cloudigan.net/v1/send';
const fromEmail = process.env.MAIL_FROM || 'notifications@cloudigan.com';
const fromName = process.env.MAIL_FROM_NAME || 'Homelab Alertmanager';

if (!key) {
  console.error('MAIL_API_KEY is required');
  process.exit(1);
}

function addresses(field) {
  if (!field || !Array.isArray(field.value)) return [];
  return field.value.map((item) => item.address).filter(Boolean);
}

function envelopeRecipients(session) {
  if (!session || !session.envelope || !Array.isArray(session.envelope.rcptTo)) return [];
  return session.envelope.rcptTo.map((item) => item && item.address).filter(Boolean);
}

async function sendViaGateway(to, subject, html, text) {
  const response = await fetch(url, {
    method: 'POST',
    headers: {
      Authorization: `Bearer ${key}`,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      to,
      subject: subject || '(no subject)',
      html: html || undefined,
      text: text || undefined,
      fromEmail,
      fromName,
      tags: { app: 'alertmanager' },
    }),
  });
  const body = await response.text();
  if (!response.ok) {
    throw new Error(`mail api ${response.status} ${body.slice(0, 180)}`);
  }
}

const server = new SMTPServer({
  authOptional: true,
  disabledCommands: ['AUTH'],
  onData(stream, session, callback) {
    simpleParser(stream)
      .then(async (parsed) => {
        // Use the SMTP envelope. Postfix aliases rewrite RCPT TO, while the
        // To: header can still be a local root@ address that Microsoft cannot deliver.
        const to = envelopeRecipients(session);
        if (to.length === 0) to.push(...addresses(parsed.to));
        if (to.length === 0) throw new Error('message has no recipient');
        console.log(`Forwarding alert email to ${to.join(',')}: ${parsed.subject || ''}`);
        await sendViaGateway(to, parsed.subject, parsed.html, parsed.text);
        console.log(`Sent via Cloudigan Mail as ${fromEmail}`);
        callback();
      })
      .catch((error) => {
        console.error(`Email relay failed: ${error.message}`);
        callback(error);
      });
  },
});

server.listen(2525, '127.0.0.1', () => {
  console.log(`Alertmanager email relay listening on 127.0.0.1:2525 as ${fromEmail}`);
});

server.on('error', (err) => {
  console.error('SMTP Server error:', err);
});

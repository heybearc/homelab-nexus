const { SMTPServer } = require('smtp-server');
const { simpleParser } = require('mailparser');

const port = Number(process.env.PORT || 2525);
const key = process.env.MAIL_API_KEY;
const url = process.env.MAIL_URL || 'https://mail.cloudigan.net/v1/send';
const fromEmail = process.env.MAIL_FROM || 'hello@cloudigan.com';
const fromName = process.env.MAIL_FROM_NAME || 'Cloudigan';

if (!key) {
  console.error('MAIL_API_KEY is required');
  process.exit(1);
}

function addresses(field) {
  if (!field || !Array.isArray(field.value)) return [];
  return field.value.map((item) => item.address).filter(Boolean);
}

const server = new SMTPServer({
  authOptional: true,
  disabledCommands: ['STARTTLS'],
  onAuth(auth, session, callback) {
    callback(null, { user: auth.username || 'chatwoot' });
  },
  onData(stream, session, callback) {
    simpleParser(stream)
      .then(async (mail) => {
        const to = addresses(mail.to);
        if (to.length === 0 && session.envelope && Array.isArray(session.envelope.rcptTo)) {
          for (const rcpt of session.envelope.rcptTo) {
            if (rcpt && rcpt.address) to.push(rcpt.address);
          }
        }
        if (to.length === 0) throw new Error('message has no recipient');
        const response = await fetch(url, {
          method: 'POST',
          headers: {
            Authorization: `Bearer ${key}`,
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            to,
            subject: mail.subject || '(no subject)',
            html: mail.html || undefined,
            text: mail.text || undefined,
            fromName,
            fromEmail,
            tags: { app: 'chatwoot' },
          }),
        });
        const body = await response.text();
        if (!response.ok) {
          throw new Error(`mail api ${response.status} ${body.slice(0, 180)}`);
        }
        console.log(`sent ${to.join(',')} ${mail.subject || ''}`);
        callback();
      })
      .catch((error) => {
        console.error(`relay failed: ${error.message}`);
        callback(new Error('Mail relay failed'));
      });
  },
});

server.on('error', (error) => {
  console.error(`smtp error: ${error.message}`);
});

server.listen(port, '0.0.0.0', () => {
  console.log(`chatwoot mail relay listening on ${port} from ${fromEmail}`);
});

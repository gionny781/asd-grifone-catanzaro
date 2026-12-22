/**
 * Modulo "Scrivici" del sito asdgrifonecz.it
 * Da incollare in script.google.com (account asdgrifonecz@gmail.com) e pubblicare come App web.
 * Per ogni messaggio: notifica sul bot Telegram, email alla società, riga nel foglio "Contatti sito Grifone".
 * Il token del bot va in Impostazioni progetto → Proprietà dello script → TELEGRAM_TOKEN.
 */
const CHAT_ID = '55204847';            // chat Telegram di Giovanni (bot del Grifone)
const MAX_ORA = 30;                    // limite anti-abuso: massimo messaggi all'ora

function doPost(e) {
  try {
    const d = JSON.parse((e && e.postData && e.postData.contents) || '{}');
    if (d.botcheck) return risposta(true);                       // trappola anti-spam: fingi ok
    const pulito = (v, n) => String(v || '').replace(/[\u0000-\u001f\u007f]/g, ' ').trim().slice(0, n);
    const m = {
      nome: pulito(d.nome, 80), email: pulito(d.email, 120), telefono: pulito(d.telefono, 30),
      motivo: pulito(d.motivo, 60), messaggio: String(d.messaggio || '').trim().slice(0, 3000),
    };
    if (!m.nome || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(m.email) || !m.messaggio || !d.privacy) {
      return risposta(false, 'Dati mancanti');
    }
    const cache = CacheService.getScriptCache();
    const n = Number(cache.get('conta') || 0);
    if (n >= MAX_ORA) return risposta(false, 'Troppi messaggi, riprova più tardi');
    cache.put('conta', String(n + 1), 3600);

    const quando = Utilities.formatDate(new Date(), 'Europe/Rome', 'dd/MM/yyyy HH:mm');
    foglio().appendRow([quando, m.nome, m.email, m.telefono, m.motivo, m.messaggio]);

    MailApp.sendEmail({
      to: Session.getEffectiveUser().getEmail(),
      replyTo: m.email,
      name: 'Sito A.S.D. Grifone Catanzaro',
      subject: `Sito Grifone – ${m.motivo || 'Messaggio'}: ${m.nome}`,
      body: `Nuovo messaggio dal modulo del sito (${quando})\n\nNome: ${m.nome}\nEmail: ${m.email}\n` +
            `Telefono: ${m.telefono || '—'}\nMotivo: ${m.motivo || '—'}\n\n${m.messaggio}\n\n` +
            `Premi "Rispondi" per scrivere direttamente a ${m.nome}.`,
    });

    telegram(`📩 <b>Nuovo messaggio dal sito</b>\n\n👤 ${html(m.nome)}\n✉️ ${html(m.email)}` +
             (m.telefono ? `\n📞 ${html(m.telefono)}` : '') + `\n🏷️ ${html(m.motivo || '—')}\n\n${html(m.messaggio)}`);
    return risposta(true);
  } catch (err) {
    console.error(err);
    return risposta(false, 'Errore');
  }
}

function doGet() { return risposta(true, 'Modulo Grifone attivo'); }

function foglio() {
  const p = PropertiesService.getScriptProperties();
  let id = p.getProperty('SHEET_ID'), ss;
  try { ss = id && SpreadsheetApp.openById(id); } catch (e) { ss = null; }
  if (!ss) {
    ss = SpreadsheetApp.create('Contatti sito Grifone');
    ss.getSheets()[0].appendRow(['Data', 'Nome', 'Email', 'Telefono', 'Motivo', 'Messaggio']);
    ss.getSheets()[0].setFrozenRows(1);
    p.setProperty('SHEET_ID', ss.getId());
  }
  return ss.getSheets()[0];
}

function telegram(testo) {
  const token = String(PropertiesService.getScriptProperties().getProperty('TELEGRAM_TOKEN') || '').trim();
  if (!token) { console.log('❌ Manca la proprietà TELEGRAM_TOKEN nelle impostazioni del progetto'); return; }
  const r = UrlFetchApp.fetch(`https://api.telegram.org/bot${token}/sendMessage`, {
    method: 'post', contentType: 'application/json', muteHttpExceptions: true,
    payload: JSON.stringify({ chat_id: CHAT_ID, text: testo.slice(0, 4000), parse_mode: 'HTML' }),
  });
  console.log('Telegram risponde: ' + r.getResponseCode() + ' ' + r.getContentText().slice(0, 300));
}

const html = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const risposta = (ok, msg) => ContentService.createTextOutput(JSON.stringify({ success: ok, message: msg || '' }))
  .setMimeType(ContentService.MimeType.JSON);

/** Premi ▶ Esegui su questa funzione per provare: crea il foglio e ti manda un messaggio sul bot. */
function prova() {
  foglio();
  telegram('✅ Modulo del sito collegato al bot del Grifone!');
}

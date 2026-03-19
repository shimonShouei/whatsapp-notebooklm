const { Client, LocalAuth, MessageMedia } = require('whatsapp-web.js');
const qrcode = require('qrcode-terminal');
const axios = require('axios');
const fs = require('fs');

const FLASK_URL = process.env.FLASK_URL || 'http://localhost:5000';

const client = new Client({
    authStrategy: new LocalAuth({ dataPath: './.wwebjs_auth' }),
    puppeteer: {
        headless: true,
        args: [
            '--no-sandbox',
            '--disable-setuid-sandbox',
            '--disable-dev-shm-usage',
            '--disable-features=NetworkService',
            '--disable-features=VizDisplayCompositor',
            '--no-first-run',
        ],
    },
});

client.on('qr', (qr) => {
    console.log('Scan the QR code below to log in:');
    qrcode.generate(qr, { small: true });
});

client.on('ready', () => {
    console.log('WhatsApp bot is ready.');
});

client.on('auth_failure', (msg) => {
    console.error('Authentication failed:', msg);
});

client.on('message_create', async (message) => {
    const body = message.body.trim();
    console.log(`[message] from=${message.from} fromMe=${message.fromMe} body="${body}"`);
    let chat;
    try {
        chat = await message.getChat();
    } catch (_) {
        console.log('[message] skipped - unsupported chat type');
        return; // Skip unsupported chat types (e.g. WhatsApp Channels)
    }
    console.log(`[chat] isGroup=${chat.isGroup}`);

    // In groups, only respond to explicit commands
    if (chat.isGroup && !body.startsWith('/')) return;

    // In private chats, only respond to commands (not every message)
    if (!chat.isGroup && !body.startsWith('/')) return;

    if (body === '/start') {
        await message.reply(
            'Welcome to the WhatsApp-to-NotebookLM Audio Overview bot!\n\n' +
            'Send me a WhatsApp chat export (paste the text) and I\'ll generate ' +
            'a podcast-style audio overview for you.\n\n' +
            'Commands:\n' +
            '/start - Show this message\n' +
            '/help - Show usage instructions\n' +
            '/summarize - Generate audio from the last message in this chat'
        );
        return;
    }

    if (body === '/help') {
        await message.reply(
            'How to use this bot:\n\n' +
            '1. Open a WhatsApp chat you want summarized\n' +
            '2. Export the chat (without media)\n' +
            '3. Copy the exported text and paste it here\n' +
            '4. Wait for the audio overview to be generated\n\n' +
            'Or send /summarize to automatically generate an audio overview ' +
            'from the last message in this chat.\n\n' +
            'The bot will parse your chat, create a NotebookLM notebook, ' +
            'generate a podcast-style audio summary, and send it back as an MP3.'
        );
        return;
    }

    if (body === '/summarize') {
        try {
            const messages = await chat.fetchMessages({ limit: 10 });
            const target = messages.find(
                (m) => m.id._serialized !== message.id._serialized && m.body.trim() && !m.body.trim().startsWith('/')
            );

            if (!target || !target.body.trim()) {
                await message.reply('No suitable text message found to summarize.');
                return;
            }

            await message.reply('Fetching the last message and generating audio overview... This may take several minutes.');

            const contact = await target.getContact();
            const senderName = contact.pushname || contact.number || 'Unknown';
            const text = `${senderName}: ${target.body}`;

            await callApiAndSendAudio(message, text);
        } catch (err) {
            console.error('/summarize error:', err);
            await message.reply('An error occurred while fetching the chat. Please try again later.');
        }
        return;
    }

});

async function callApiAndSendAudio(message, text) {
    let audioPath = null;
    try {
        console.log(`[audio] calling Flask with text length: ${text.length}`);
        const response = await axios.post(`${FLASK_URL}/generate`, { text }, {
            timeout: 1_320_000,
        });
        console.log(`[audio] Flask response status: ${response.status}, data: ${JSON.stringify(response.data)}`);
        audioPath = response.data.audio_path;
        console.log(`[audio] path received: ${audioPath}`);

        const media = MessageMedia.fromFilePath(audioPath);
        console.log(`[audio] media loaded (size: ${media.data.length} chars), sending...`);
        await client.sendMessage(message.from, media, { sendMediaAsDocument: true, caption: 'Here is your audio overview!' });
        console.log(`[audio] sent successfully`);
    } catch (err) {
        console.error('callApiAndSendAudio error:', err?.response?.data || err.message, err.stack);
        await message.reply('An error occurred while generating the audio overview. Please try again later.');
    } finally {
        if (audioPath) {
            try { fs.unlinkSync(audioPath); } catch (_) {}
        }
    }
}

client.initialize();

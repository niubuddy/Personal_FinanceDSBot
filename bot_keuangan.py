import os
import sqlite3
from flask import Flask
import telebot

# Ganti dengan Token Bot Telegram Anda
TOKEN = '9029593929:AAFtCYYTLZompz5_j8TEWs9PLxpOXrb56Rs'
bot = telebot.TeleBot(TOKEN)


# Inisialisasi Database SQLite
def init_db():
  conn = sqlite3.connect('finansial.db')
  cursor = conn.cursor()
  cursor.execute('''
        CREATE TABLE IF NOT EXISTS keuangan (
            kategori TEXT PRIMARY KEY,
            total REAL
        )
    ''')

  default_categories = {
      'DANA DARURAT': 0.0,
      'INVESTASI': 0.0,
      'MODAL USAHA': 0.0,
      'GOLD': 0.0,
  }
  for kat, val in default_categories.items():
    cursor.execute(
        'INSERT OR IGNORE INTO keuangan (kategori, total) VALUES (?, ?)',
        (kat, val),
    )
  conn.commit()
  conn.close()


init_db()


# Fungsi untuk mengupdate saldo (bisa bertambah atau berkurang)
def update_saldo(kategori, jumlah):
  conn = sqlite3.connect('finansial.db')
  cursor = conn.cursor()
  cursor.execute(
      'UPDATE keuangan SET total = total + ? WHERE kategori = ?',
      (jumlah, kategori),
  )
  conn.commit()
  cursor.execute('SELECT total FROM keuangan WHERE kategori = ?', (kategori,))
  res = cursor.fetchone()
  conn.close()
  return res[0] if res else 0.0


# Fungsi untuk mengambil semua saldo
def get_all_saldo():
  conn = sqlite3.connect('finansial.db')
  cursor = conn.cursor()
  cursor.execute('SELECT kategori, total FROM keuangan')
  rows = cursor.fetchall()
  conn.close()
  return rows


# Perintah /start
@bot.message_handler(commands=['start', 'help'])
def send_welcome(message):
  help_text = (
      '🤖 *BOT LAPORAN KEUANGAN*\n\n'
      '📌 *Cara Setor (Tambah Dana):*\n'
      '👉 `/setor [kategori] [jumlah]`\n'
      '_Contoh:_ `/setor darurat 2000000`\n\n'
      '📤 *Cara Tarik (Kurangi Dana):*\n'
      '👉 `/tarik [kategori] [jumlah]`\n'
      '_Contoh:_ `/tarik darurat 1000000`\n\n'
      'Kategori yang tersedia:\n'
      '• `darurat` (Dana Darurat)\n'
      '• `investasi` (Investasi)\n'
      '• `modal` (Modal Usaha)\n\n'
      '• `gold` (Gold)\n\n'
      '📊 *Cek Saldo Keseluruhan:*\n'
      '👉 `/total`'
  )
  bot.reply_to(message, help_text, parse_mode='Markdown')


# Perintah /setor (Menambah Dana)
@bot.message_handler(commands=['setor'])
def setor_dana(message):
  try:
    parts = message.text.split()
    if len(parts) < 3:
      bot.reply_to(
          message,
          '⚠️ Format salah!\nGunakan: `/setor [kategori] [jumlah]`\nContoh:'
          ' `/setor darurat 2000000`',
          parse_mode='Markdown',
      )
      return

    kat_input = parts[1].lower()
    jumlah = float(parts[2])

    mapping = {
        'darurat': 'DANA DARURAT',
        'investasi': 'INVESTASI',
        'modal': 'MODAL USAHA',
        'gold': 'GOLD',
    }

    if kat_input not in mapping:
      bot.reply_to(
          message,
          '❌ Kategori tidak dikenali! Gunakan: `darurat`, `investasi`, atau'
          ' `modal`',
          parse_mode='Markdown',
      )
      return

    kategori_db = mapping[kat_input]
    new_total = update_saldo(kategori_db, jumlah)

    response = (
        f'✅ *SETORAN BERHASIL DICATAT*\n\n'
        f'📌 Kategori: *{kategori_db}*\n'
        f'➕ Masuk: Rp {jumlah:,.0f}\n'
        f'-----------------------------------\n'
        f'💰 Total {kategori_db} saat ini: *Rp {new_total:,.0f}*'
    )
    bot.reply_to(message, response, parse_mode='Markdown')

  except ValueError:
    bot.reply_to(
        message,
        '❌ Jumlah nominal harus berupa angka!\nContoh: `/setor darurat'
        ' 2000000`',
        parse_mode='Markdown',
    )


# Perintah /tarik (Mengurangi Dana)
@bot.message_handler(commands=['tarik'])
def tarik_dana(message):
  try:
    parts = message.text.split()
    if len(parts) < 3:
      bot.reply_to(
          message,
          '⚠️ Format salah!\nGunakan: `/tarik [kategori] [jumlah]`\nContoh:'
          ' `/tarik darurat 1000000`',
          parse_mode='Markdown',
      )
      return

    kat_input = parts[1].lower()
    jumlah = float(parts[2])

    mapping = {
        'darurat': 'DANA DARURAT',
        'investasi': 'INVESTASI',
        'modal': 'MODAL USAHA',
    }

    if kat_input not in mapping:
      bot.reply_to(
          message,
          '❌ Kategori tidak dikenali! Gunakan: `darurat`, `investasi`, atau'
          ' `modal`',
          parse_mode='Markdown',
      )
      return

    kategori_db = mapping[kat_input]

    # Mengirim nilai negatif agar saldo di database berkurang
    new_total = update_saldo(kategori_db, -jumlah)

    response = (
        f'📤 *PENARIKAN BERHASIL DICATAT*\n\n'
        f'📌 Kategori: *{kategori_db}*\n'
        f'➖ Keluar: Rp {jumlah:,.0f}\n'
        f'-----------------------------------\n'
        f'💰 Total {kategori_db} saat ini: *Rp {new_total:,.0f}*'
    )
    bot.reply_to(message, response, parse_mode='Markdown')

  except ValueError:
    bot.reply_to(
        message,
        '❌ Jumlah nominal harus berupa angka!\nContoh: `/tarik darurat'
        ' 1000000`',
        parse_mode='Markdown',
    )


# Perintah /total untuk cek semua
@bot.message_handler(commands=['total', 'cek'])
def cek_total(message):
  rows = get_all_saldo()
  response = '📊 *REKAPITULASI LAPORAN KEUANGAN*\n\n'
  total_keseluruhan = 0

  for kat, val in rows:
    response += f'🔹 *{kat}*: Rp {val:,.0f}\n'
    total_keseluruhan += val

  response += '-----------------------------------\n'
  response += f'💎 *TOTAL KESELURUHAN*: Rp {total_keseluruhan:,.0f}'

  bot.reply_to(message, response, parse_mode='Markdown')


if __name__ == '__main__':
  print('Bot laporan keuangan sedang berjalan...')
  bot.infinity_polling()

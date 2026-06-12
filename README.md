# EAI Cinema Ticket Booking Integration System

Sistem integrasi pemesanan tiket bioskop online berbasis **Event-Driven Microservices** untuk memenuhi tugas mata kuliah Enterprise Application Integration (EAI). Proyek ini mensimulasikan integrasi ujung-ke-ujung (*end-to-end*) pemesanan tiket bioskop secara aman, terpisah, dan *asynchronous*.

---

## 1. Deskripsi Sistem & Arsitektur

Sistem ini terdiri dari **5 Microservices** independen yang berkomunikasi menggunakan kombinasi **REST API (HTTP)** dan **Message Broker (RabbitMQ)** dengan mematuhi pola-pola *Enterprise Integration Patterns* (EIP):

*   **Nginx API Gateway**: Bertindak sebagai pintu masuk tunggal (port `8000`) untuk merutekan permintaan REST ke masing-masing microservice secara terpusat.
*   **Canonical Data Model (CDM)**: Setiap pesan yang dilemparkan ke RabbitMQ dibungkus dalam struktur amplop standar yang memiliki metadata *header* dan *payload*.
*   **Content-Based Message Router**: Modul *Daemon* mandiri yang mengonsumsi semua pesan masuk dari queue `integration.router`, menganalisis tipe event pada *header*, dan mendistribusikannya secara dinamis.
*   **Publish-Subscribe (Pub-Sub)**: Menggunakan exchange jenis `fanout` (`payment.success`) untuk menyebarkan notifikasi pembayaran sukses secara bersamaan ke Seat Management Service (untuk kunci kursi) dan Notification Service (untuk cetak tiket XML).
*   **Dead-Letter Queue (DLQ)**: Penanganan kesalahan otomatis di mana pesan yang gagal diproses atau gagal dirutekan akan dipindahkan ke `dead_letter_queue`.
*   **Database Per Service**: Setiap service memiliki database MySQL tersendiri (total 5 database), mencegah adanya *direct query sharing* antar-service.

---

## 2. Daftar Sistem & Endpoints

Seluruh endpoint di bawah ini dapat diakses melalui **Nginx API Gateway (Port 8000)**:

### 1. Schedule Service (Port 8001)
Mengelola data jam tayang film dan harga tiket bioskop.
*   `GET /schedules` - Mendapatkan seluruh daftar jadwal film yang aktif.
*   `POST /schedules` - Menambahkan jadwal film baru.

### 2. Booking Service (Port 8002)
Mengelola data pesanan tiket awal.
*   `POST /bookings` - Membuat pesanan tiket baru (Status awal: `PENDING`, memicu event `booking.created`).
*   `GET /bookings` - Mendapatkan seluruh daftar riwayat booking.
*   `GET /bookings/<id>` - Mendapatkan detail data booking tertentu.
*   `PUT /bookings/<id>/status` - Memperbarui status booking (Digunakan secara internal setelah konfirmasi pembayaran).

### 3. Payment Service (Port 8003)
Mencatat tagihan pembayaran dan mensimulasikan transaksi perbankan.
*   `GET /payments` - Mendapatkan seluruh riwayat transaksi pembayaran.
*   `GET /payments/<id>` - Mendapatkan detail transaksi tertentu.

### 4. Seat Management Service (Port 8004)
Mengelola status ketersediaan denah kursi penonton.
*   `GET /seats` - Mendapatkan layout status kursi (bisa difilter `?schedule_id=X`).
*   `GET /seats/check` - Mengecek apakah daftar kursi tertentu (`?schedule_id=1&seats=A1,A2`) berstatus tersedia (*available*).

### 5. Notification Service (Port 8005)
Menyimpan arsip e-ticket berformat XML dan menangani notifikasi pelanggan.
*   `GET /notifications` - Mendapatkan daftar log pengiriman notifikasi.
*   `GET /notifications/<id>` - Mendapatkan data metadata notifikasi tertentu.
*   `GET /notifications/<id>/xml` - Mengambil dokumen tiket elektronik dalam format **XML mentah**.

---

## 3. Format Data Tiap Sistem

### A. Format Pesan Pesan RabbitMQ (Canonical Data Model - CDM)
Setiap pesan antar-layanan dibungkus menggunakan kelas `MessageAdapter` ke dalam format CDM JSON berikut:

```json
{
  "header": {
    "message_id": "c1a2f64d-5872-42da-91ab-2a8b3d681c22",
    "correlation_id": "7caf9222-7f7a-4cac-8f32-12f90e3f6352",
    "event_type": "booking.created",
    "timestamp": "2026-06-12T10:41:23Z",
    "sender": "booking-service"
  },
  "payload": {
    "booking_id": "7caf9222-7f7a-4cac-8f32-12f90e3f6352",
    "schedule_id": 1,
    "customer_name": "John Doe",
    "seat_number": "A1,A2",
    "total_price": 100000.0
  }
}
```

### B. Format E-Ticket Notification Service (XML)
Notification Service menerjemahkan payload JSON dari event `payment.success` menjadi dokumen XML standar universitas seperti berikut:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<eticket>
  <ticket_id>a3cb5722-da27-437f-a4a0-6c60adf76242</ticket_id>
  <booking_reference>7caf9222-7f7a-4cac-8f32-12f90e3f6352</booking_reference>
  <customer>
    <name>John Doe</name>
    <email>john_doe@example.com</email>
  </customer>
  <show>
    <movie_title>Doctor Strange in the Multiverse of Madness</movie_title>
    <showtime>2026-06-15T14:00:00</showtime>
    <studio>Studio 1</studio>
  </show>
  <seats>A1,A2</seats>
  <payment>
    <amount_paid>100000.0</amount_paid>
    <currency>IDR</currency>
    <status>PAID</status>
  </payment>
</eticket>
```

---

## 4. Cara Menjalankan Aplikasi

Ikuti panduan berikut untuk menjalankan seluruh ekosistem di komputer lokal Anda:

### Langkah 1: Clone Repositori
```bash
git clone https://github.com/username-anda/tubes-iae-booking.git
cd tubes-iae-booking
```

### Langkah 2: Setup Konfigurasi (.env)
Salin contoh file environment variable yang disediakan dan sesuaikan jika diperlukan:
```bash
cp .env.example .env
```

### Langkah 3: Jalankan Menggunakan Docker Compose
Jalankan perintah berikut untuk mengunduh base image, melakukan build container microservices, dan menyalakan semua service di background secara otomatis:
```bash
docker compose up --build -d
```

### Langkah 4: Akses Aplikasi
*   **Web Testing Portal (Dashboard)**: Buka browser dan akses **`http://localhost:8000/`** untuk mencoba sistem pemesanan tiket dengan antarmuka grafis yang ramap pengguna.
*   **Swagger API Docs**: Buka **`http://localhost:8000/docs.html`** untuk melihat daftar endpoint dan mencoba REST API secara interaktif.
*   **RabbitMQ Dashboard**: Akses **`http://localhost:15672/`** (Username: `guest` | Password: `guest`) untuk memonitor antrean pesan.

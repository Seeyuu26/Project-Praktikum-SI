import os

class Config:
    # Pengaturan Koneksi Database MySQL
    # Sesuaikan dengan settingan XAMPP/Localhost kamu
    DB_HOST = "localhost"
    DB_USER = "root"         # Username default XAMPP biasanya 'root'
    DB_PASSWORD = ""         # Password default XAMPP biasanya kosong
    DB_NAME = "db_gdss_promosi"
    
    # Secret Key untuk keamanan Session (Wajib ada untuk fitur Login)
    # Ini menghasilkan string acak setiap kali restart, atau bisa diganti string tetap
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'kunci_rahasia_project_gdss_2024'
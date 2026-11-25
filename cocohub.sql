CREATE TYPE tipe_peran  AS ENUM ('Penjual', 'Pembeli', 'Admin');
CREATE TYPE tipe_grade  AS ENUM ('A', 'B', 'C');
CREATE TYPE tipe_status AS ENUM ('Menunggu', 'Selesai');

-- Tabel akun
CREATE TABLE akun (
    id_akun   SERIAL PRIMARY KEY,
    username  VARCHAR(50) UNIQUE NOT NULL,
    password  VARCHAR(64) NOT NULL,          
    peran     tipe_peran NOT NULL
);

-- Tabel batch kakao
CREATE TABLE batch_kakao (
    id_batch_kakao  VARCHAR(20) PRIMARY KEY,
    id_penjual      INTEGER NOT NULL REFERENCES akun(id_akun),
    berat_biji      NUMERIC(10,2) NOT NULL CHECK (berat_biji >= 0),
    kadar_air       NUMERIC(5,2)  NOT NULL,
    grade           tipe_grade NOT NULL,
    harga_per_kg    INTEGER NOT NULL
);

-- Tabel transaksi
CREATE TABLE transaksi (
    id_transaksi    SERIAL PRIMARY KEY,
    id_batch_kakao  VARCHAR(20) NOT NULL REFERENCES batch_kakao(id_batch_kakao),
    id_pembeli      INTEGER NOT NULL REFERENCES akun(id_akun),
    jumlah          NUMERIC(10,2) NOT NULL,
    total_harga     INTEGER NOT NULL,
    tanggal         TIMESTAMP NOT NULL,
    status          tipe_status NOT NULL DEFAULT 'Menunggu'
);

INSERT INTO akun (username, password, peran)
VALUES ('admin', '240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9', 'Admin');

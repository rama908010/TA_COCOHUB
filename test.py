import psycopg2

try:
    conn = psycopg2.connect(
        host="localhost",
        port=5432,
        dbname="COCOHUB",
        user="postgres",
        password="25smart25"
    )

    print("BERHASIL KONEK!")
    conn.close()

except Exception as e:
    print(e)
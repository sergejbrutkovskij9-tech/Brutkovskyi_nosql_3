# convert.py - запустити один раз перед завантаженням
import csv
import os

SRC = "ml-1m"
os.makedirs("import", exist_ok=True)

# movies.dat: MovieID::Title::Genres
with open(f"{SRC}/movies.dat", encoding="latin-1") as f_in, \
     open("import/movies.csv", "w", newline="", encoding="utf-8") as f_out:
    writer = csv.writer(f_out)
    writer.writerow(["movieId", "title", "genres"])
    n = 0
    for line in f_in:
        parts = line.strip().split("::")
        writer.writerow(parts)
        n += 1
    print("movies:", n)

# ratings.dat: UserID::MovieID::Rating::Timestamp
with open(f"{SRC}/ratings.dat", encoding="latin-1") as f_in, \
     open("import/ratings.csv", "w", newline="", encoding="utf-8") as f_out:
    writer = csv.writer(f_out)
    writer.writerow(["userId", "movieId", "rating", "timestamp"])
    n = 0
    for line in f_in:
        parts = line.strip().split("::")
        writer.writerow(parts)
        n += 1
    print("ratings:", n)

# users.dat: UserID::Gender::Age::Occupation::Zip
with open(f"{SRC}/users.dat", encoding="latin-1") as f_in, \
     open("import/users.csv", "w", newline="", encoding="utf-8") as f_out:
    writer = csv.writer(f_out)
    writer.writerow(["userId", "gender", "age", "occupation"])
    n = 0
    for line in f_in:
        parts = line.strip().split("::")
        writer.writerow(parts[:4])  # zip не потрібен
        n += 1
    print("users:", n)

# перевірка що latin-1 прочитався правильно (є назви з é, ü і т.д.)
with open("import/movies.csv", encoding="utf-8") as f:
    special = [l.strip() for l in f if any(ord(c) > 127 for c in l)]
print("назв з не-ASCII символами:", len(special))
for l in special[:5]:
    print("  ", l)

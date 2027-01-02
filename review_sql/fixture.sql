CREATE TABLE accounts (id TEXT PRIMARY KEY NOT NULL, active INTEGER NOT NULL);
CREATE TABLE orders (id INTEGER PRIMARY KEY, account_id TEXT NOT NULL REFERENCES accounts(id), state TEXT NOT NULL, day_no INTEGER NOT NULL CHECK(typeof(day_no) = 'integer'), cents INTEGER NOT NULL);
CREATE TABLE samples (account_id TEXT NOT NULL, split TEXT NOT NULL, period INTEGER NOT NULL);
CREATE TABLE events (id INTEGER NOT NULL, event_day INTEGER NOT NULL, batch INTEGER NOT NULL);
INSERT INTO accounts VALUES ('A',1), ('B',1), ('C',0), ('D',1);
INSERT INTO orders VALUES (11,'A','paid',30,600), (12,'A','open',31,900), (13,'C','paid',31,400), (14,'D','open',29,100), (15,'C','paid',32,300);
INSERT INTO samples VALUES ('A','train',1), ('A','test',2), ('B','test',2), ('C','train',1), ('D','test',2);
INSERT INTO events VALUES (71,1,1), (72,1,1), (71,1,2), (72,1,2), (73,1,2), (74,2,1);

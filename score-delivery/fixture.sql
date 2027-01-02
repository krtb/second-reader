-- Fictional daily snapshot. All three inventories are complete for this example.
-- The primary key is the account. Day 2 is the reporting day.
-- last_change is the last time the numeric value changed in the destination.
-- display_seen = 1 means someone inspected the screen, even if it was blank.
CREATE TABLE expected(account TEXT PRIMARY KEY, eligible INTEGER NOT NULL, mapped INTEGER NOT NULL);
CREATE TABLE scores(account TEXT NOT NULL, day INTEGER NOT NULL, score INTEGER NOT NULL, PRIMARY KEY(account, day));
CREATE TABLE destination(account TEXT PRIMARY KEY, score INTEGER NOT NULL, last_change INTEGER NOT NULL);
CREATE TABLE screen(account TEXT PRIMARY KEY, display_seen INTEGER NOT NULL, score INTEGER);
INSERT INTO expected VALUES ('A',1,1), ('B',0,1), ('C',1,1), ('D',1,1),
 ('E',1,1), ('F',1,1), ('G',1,1), ('H',1,0), ('I',1,1);
INSERT INTO scores VALUES ('A',1,72), ('A',2,72), ('B',1,48), ('C',1,33),
 ('D',1,42), ('D',2,86), ('E',2,64), ('F',2,0), ('G',2,78), ('H',2,22), ('I',2,19);
INSERT INTO destination VALUES ('A',72,1), ('B',48,1), ('C',33,1), ('D',42,1),
 ('E',64,2), ('F',0,2), ('G',78,2);
INSERT INTO screen VALUES ('A',1,72), ('B',1,48), ('C',1,33), ('D',1,42), ('E',1,NULL),
 ('F',1,0), ('G',0,NULL), ('H',0,NULL), ('I',1,NULL);

-- Создание таблиц.
--DROP TABLE IF EXISTS learning_stats;
--DROP TABLE IF EXISTS user_words;
--DROP TABLE IF EXISTS common_words;
--DROP TABLE IF EXISTS users;

-- 1. Создание таблицы users
CREATE TABLE IF NOT EXISTS users
(
    id serial PRIMARY KEY,
    username varchar(100) UNIQUE NOT NULL,
    created_at timestamp DEFAULT now()
);

-- 2. Создание таблицы common_words
CREATE TABLE IF NOT EXISTS common_words
(
    id serial PRIMARY KEY,
    russian_word varchar(50) NOT NULL,
    english_word varchar(50) NOT NULL,
    created_at timestamp DEFAULT now(),
    UNIQUE (russian_word, english_word)
);

-- 3. Создание таблицы user_words
CREATE TABLE IF NOT EXISTS user_words
(
    id serial PRIMARY KEY,
    user_id int NOT NULL, 
    russian_word varchar(50) NOT NULL,
    english_word varchar(50) NOT NULL,
    created_at timestamp DEFAULT now(),
    CONSTRAINT fk_user_words
	    FOREIGN KEY(user_id)
	    REFERENCES users(id) 
	    ON DELETE CASCADE,
	UNIQUE (user_id, russian_word, english_word)
	);

-- 4. Создание таблицы learning_stats
CREATE TABLE IF NOT EXISTS learning_stats
(
    id serial PRIMARY KEY,
    user_id int NOT NULL,
    word_id int NOT NULL,
    correct_answers int NOT NULL DEFAULT 0, 
    total_attempts int NOT NULL DEFAULT 0,
    last_reviewed timestamp NULL DEFAULT NULL,
    UNIQUE (user_id, word_id),
    CONSTRAINT fk_user_stats
        FOREIGN KEY(user_id)
        REFERENCES users(id)
        ON DELETE CASCADE,
    CONSTRAINT fk_word_stats
        FOREIGN KEY(word_id)
        REFERENCES user_words(id)
        ON DELETE CASCADE     
);




"""
EnglishCard - Приложение для изучения английского языка
Базовый файл-заготовка для курсовой работы
Студенту необходимо доработать этот файл в соответствии с заданием
"""

import streamlit as st
import psycopg2
import pandas as pd
import random
import os

from dotenv import load_dotenv
from psycopg2.extras import RealDictCursor

# ============================================================
# НАСТРОЙКА СТРАНИЦЫ
# ============================================================
st.set_page_config(
    page_title="EnglishCard - Изучение английского", page_icon="📚", layout="wide"
)


# ============================================================
# РАБОТА С БАЗОЙ ДАННЫХ (НЕОБХОДИМО РЕАЛИЗОВАТЬ)
# ============================================================


def get_db_connection():
    """
    Подключение к PostgreSQL.
    Параметры для входа берутся из переменных окружения файл .env
    """
    try:
        conn = psycopg2.connect(
            database=os.getenv("NAME_DB", "english_card"),
            host=os.getenv("HOST_DB", "localhost"),
            port=int(os.getenv("PORT_DB", 5432)),
            user=os.getenv("USER_DB", "postgres"),
            password=os.getenv("PASSWORD_DB", "postgres"),
        )
        return conn
    except psycopg2.Error as e:
        print(f"Ошибка подключения к БД: {e}")
        raise


def init_database(conn):
    """
    Считывает файл create_tables_1.sql
    Создает таблицы в БД.
    Заполняет таблицу common_words начальными словами

    Args:
        conn: Подключение к БД
    """
    cursor = conn.cursor()

    try:
        # Создаем таблицы из SQL-файла
        with open("create_tables_1.sql", "r", encoding="utf-8") as sql_file:
            sql_script = sql_file.read()

        cursor.execute(sql_script)
        conn.commit()

        # Заполняем common_words начальными словами
        initial_words = [
            ("я", "I"),
            ("ты", "you"),
            ("мы", "we"),
            ("они", "they"),
            ("она", "she"),
            ("он", "he"),
            ("красный", "red"),
            ("белый", "white"),
            ("чёрный", "black"),
            ("синий", "blue"),
            ("читать", "to read"),
            ("писать", "to write"),
        ]

        insert_query = """
            INSERT INTO common_words (russian_word, english_word) VALUES (%s, %s)
            ON CONFLICT (russian_word, english_word) DO NOTHING                
        """
        cursor.executemany(insert_query, initial_words)
        conn.commit()
    except Exception as e:
        conn.rollback()
        print(f"Ошибка при создании таблиц: {e}")
    finally:
        cursor.close()


def login_user(conn, username):
    """
    Проверяет пользователя.
    Если пользователь существует, то возвращается его id.
    Если пользователь не существует, то создается новый пользователь, добавляется общие слова и возвращается его id.

    Args:
        conn: Подключение к БД;
        username: Имя пользователя.

    Returns:
        int: пользователь существует и при создании пользователя
        None: при ошибке

    """
    cursor = conn.cursor()

    #  Проверка валидации имя пользователя
    username = username.strip()

    if not username.isalnum():
        print(f"Некорректное имя: '{username}'")  # DEBUG
        return None

    try:
        cursor.execute(
            "SELECT id FROM users WHERE username=%s;",
            (username,),
        )
        existing_user = cursor.fetchone()

        if not existing_user:
            add_user = "INSERT INTO users (username) VALUES (%s) RETURNING id;"
            cursor.execute(add_user, (username,))
            new_id_user = cursor.fetchone()[0]

            # Копируем общие слова из common_words
            cursor.execute(
                """
                INSERT INTO user_words (user_id, russian_word, english_word)
                SELECT %s, russian_word, english_word FROM common_words
                ON CONFLICT (user_id, russian_word, english_word) DO NOTHING;
                """,
                (new_id_user,),
            )

            conn.commit()
            print(f"Пользователь {username} успешно добавлен")  # DEBUG
            return new_id_user
        else:
            print(f"Пользователь {username} уже существует")  # DEBUG
            return existing_user[0]
    except Exception as e:
        conn.rollback()
        print(f"Ошибка при проверке пользователя: {e}")
        return None
    finally:
        cursor.close()


def get_user_words(conn, user_id):
    """
    Получает все слова пользователя.

    Args:
        conn: Подключение к БД;
        user_id: id пользователя.
    Returns:
        list: список словарей в формате [{'id': 1, 'russian_word': 'красный', 'english_word': 'red'}, ...]
        пустой список: при ошибке
    """
    cursor = conn.cursor(cursor_factory=RealDictCursor)

    try:
        cursor.execute(
            """
            SELECT id, russian_word, english_word 
            FROM user_words WHERE user_id=%s ORDER BY id;
        """,
            (user_id,),
        )
        words = cursor.fetchall()
        return words
    except Exception as e:
        print(f"Ошибка: {e}")
        return []
    finally:
        cursor.close()


def add_personal_word(conn, user_id, russian_word, english_word):
    """
    Добавляет персональное слово для пользователя.
    Проверяет, нет ли уже такого слова у пользователя.
    Если слово существует - возвращает False.
    Если слово отсутсвует - добавляет - возвращает True

    Args:
        conn: Подключение к БД;
        user_id: id пользователя;
        russian_word: Слово на русском языке;
        english_word: Слово на английском языке.

    Returns:
        bool: True если слово добавлено, False если уже существует
    """
    cursor = conn.cursor()

    try:
        cursor.execute(
            """
            INSERT INTO user_words (user_id, russian_word, english_word)
            VALUES (%s, %s, %s)
            ON CONFLICT (user_id, russian_word, english_word) DO NOTHING
            RETURNING id;
            """,
            (user_id, russian_word, english_word),
        )
        existing_word = cursor.fetchone()

        conn.commit()
        print(f"Слова успешно добавлены для пользователя с id {user_id}")  # DEBUG
        return existing_word is not None
    except Exception as e:
        conn.rollback()
        print(f"Ошибка при добавлении слова: {e}")
        return False
    finally:
        cursor.close()


def delete_personal_word(conn, user_id, word_id):
    """
    Удаляет персональное слово пользователя.

    Args:
        conn: Подключение к БД;
        user_id: id пользователя;
        word_id: id персональных слов для удаления

    Returns:
        bool: True при удалении / False при отсутствии слова
    """
    cursor = conn.cursor()

    try:
        cursor.execute(
            "DELETE FROM user_words WHERE id=%s AND user_id=%s;",
            (word_id, user_id),
        )
        if cursor.rowcount > 0:
            conn.commit()
            return True
        return False
    except Exception as e:
        conn.rollback()
        print(f"Ошибка удаления слова: {e}")
        return False
    finally:
        cursor.close()


def update_stats(conn, user_id, word_id, is_correct):
    """
    Обновляет статистику изучения слов.
    Проверяет наличие записи:
    - если нет, то добавляет;
    - если есть, то обновляет.

    Args:
        conn: Подключение к БД;
        user_id: id пользователя;
        word_id: id слова
        is_correct: True - правильный ответ, False неправильный.

    Returns:
        bool: True при обновлении/добавлении записи, False при ошибке.
    """
    cursor = conn.cursor()

    try:
        cursor.execute(
            """
            INSERT INTO learning_stats
            (
                user_id,
                word_id,
                correct_answers,
                total_attempts,
                last_reviewed
            )
            VALUES (%s, %s, %s, 1, now())
            ON CONFLICT (user_id, word_id) DO UPDATE SET
                correct_answers = learning_stats.correct_answers + EXCLUDED.correct_answers,
                total_attempts = learning_stats.total_attempts + 1,
                last_reviewed = now();
            """,
            (user_id, word_id, 1 if is_correct else 0),
        )
        conn.commit()
        return True
    except Exception as e:
        conn.rollback()
        print(f"Ошибка при обновлении статистики: {e}")
        return False
    finally:
        cursor.close()


def get_statistics(conn, user_id):
    """
    Получает статистику пользователя.
    Возвращает словарь со статистикой.
    В статистику входит:
        Общее количество слов у пользователя;
        Количество слов, по которым есть статистика;
        Количество правильных ответов;
        Количество попыток;
        Процент правильных ответов;
        Список словарей по каждому слову.

    Args:
        conn: Подключение к БД;
        user_id: id пользователя.

    Returns:
        dict: словарь со статистикой пользователя

    """
    cursor = conn.cursor()

    try:
        # Общая статистика
        cursor.execute(
            """
            SELECT
                (SELECT COUNT(*) FROM user_words WHERE user_id=%s) as total_words,
                COUNT(word_id) as words_stats,
                COALESCE(SUM(correct_answers), 0) as correct_answers,
                COALESCE(SUM(total_attempts), 0) as total_attempts
            FROM learning_stats
            WHERE user_id=%s;
            """,
            (
                user_id,
                user_id,
            ),
        )
        total_values = cursor.fetchone()
        total_words = total_values[0]
        words_studied = total_values[1]
        correct_answers = total_values[2]
        total_attempts = total_values[3]

        if total_attempts > 0:
            total_accuracy = round(correct_answers / total_attempts * 100, 2)
        else:
            total_accuracy = 0.0

        # Статистика по каждому слову
        cursor.execute(
            """
            SELECT 
                ls.word_id, 
                uw.russian_word, 
                uw.english_word, 
                ls.correct_answers, 
                ls.total_attempts
            FROM learning_stats ls
            LEFT JOIN  user_words uw ON ls.word_id=uw.id
            WHERE ls.user_id=%s
            ORDER BY ls.last_reviewed DESC;
            """,
            (user_id,),
        )
        words_stats = []
        personal_stats = cursor.fetchall()
        for row in personal_stats:
            if row[4] > 0:
                personal_accuracy = round(row[3] / row[4] * 100, 2)
            else:
                personal_accuracy = 0.0
            words_stats.append(
                {
                    "word_id": row[0],
                    "russian_word": row[1],
                    "english_word": row[2],
                    "correct_answers": row[3],
                    "total_attempts": row[4],
                    "accuracy": personal_accuracy,
                }
            )
        #  Объединяем статистику
        user_stats = {
            "total_words": total_words,
            "words_studied": words_studied,
            "correct_answers": correct_answers,
            "total_attempts": total_attempts,
            "accuracy": total_accuracy,
            "words_stats": words_stats,
        }
        return user_stats
    except Exception as e:
        conn.rollback()
        print(f"ошибка получения статистики: {e}")
        return None
    finally:
        cursor.close()


# ============================================================
# ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
# ============================================================


def generate_options(correct_word, all_words):
    """
    Собирает 4 варианта ответа для викторины:
    - 1 вариант - правильный перевод;
    - 3 варианта - неверные слова из словаря пользователя.
    Если неверных слов не хватает, добавляет слова-заглушки.

    Args:
        correct_word: английский перевод правильного слова
        all_words: список словарей слов пользователя.

    Returns:
        list[str]: возвращает перемешанный список из 4 строк.
    """
    # список неверных слов
    wrong_list = [
        w["english_word"] for w in all_words if w["english_word"] != correct_word
    ]
    wrong_list = list(set(wrong_list))

    if len(wrong_list) >= 3:
        wrong_answers = random.sample(wrong_list, 3)
    else:
        # Заглушки
        stubs = [
            "this",
            "apple",
            "cow",
            "bad",
            "water",
            "book",
            "cat",
            "green",
            "to run",
            "rain",
        ]
        # Оствляем слова, которые не совпадают с правильным ответом
        stubs = [s for s in stubs if s != correct_word and s not in wrong_list]
        wrong_answers = wrong_list + random.sample(stubs, 3 - len(wrong_list))

    options = wrong_answers + [correct_word]
    random.shuffle(options)
    return options


# ============================================================
# ИНТЕРФЕЙС ПРИЛОЖЕНИЯ (НЕОБХОДИМО ДОРАБОТАТЬ)
# ============================================================

def render_sidebar():
    """
    TODO: Реализовать боковую панель с авторизацией
    - Поле для ввода имени
    - Кнопка входа
    - Приветствие после входа
    - Кнопка выхода
    """
    pass


def render_study_tab(words):
    """
    TODO: Реализовать вкладку изучения слов
    - Отображение текущего слова на русском
    - 4 кнопки с вариантами перевода
    - Обработка правильных/неправильных ответов
    - Кнопка следующего слова
    """
    pass


def render_add_word_tab():
    """
    TODO: Реализовать вкладку добавления слова
    - Поле для ввода слова на русском
    - Поле для ввода перевода
    - Кнопка добавления
    - Уведомление об успешном добавлении
    """
    pass


def render_delete_word_tab(words):
    """
    TODO: Реализовать вкладку удаления слова
    - Выпадающий список с персональными словами пользователя
    - Кнопка удаления
    - Подтверждение удаления
    """
    pass


def render_statistics_tab(user_id):
    """
    TODO: Реализовать вкладку статистики (дополнительное требование)
    - Количество изученных слов
    - Количество попыток
    - Процент правильных ответов
    - История последних попыток
    """
    pass


def render_schema():
    """
    TODO: Реализовать отображение схемы базы данных (дополнительное требование)
    """
    pass


# ============================================================
# ГЛАВНАЯ ФУНКЦИЯ
# ============================================================

def main():
    """
    Главная функция приложения
    TODO: Реализовать основную логику:
    1. Инициализация БД
    2. Авторизация пользователя
    3. Отображение вкладок с функционалом
    4. Приветственное сообщение для неавторизованных пользователей
    """
    load_dotenv()


    
    st.title("📚 EnglishCard - Изучай английский с удовольствием!")
    
    # TODO: Инициализация состояния сессии
    # st.session_state.user_id
    # st.session_state.username
    
    # TODO: Инициализация БД
    # init_database()
    
    # TODO: Боковая панель с авторизацией
    # render_sidebar()
    
    # TODO: Основной контент в зависимости от авторизации
    # if st.session_state.user_id:
    #     words = get_user_words(st.session_state.user_id)
    #     # Создание вкладок
    #     tab1, tab2, tab3, tab4 = st.tabs(["📖 Изучение", "➕ Добавить слово", "🗑️ Удалить слово", "📊 Статистика"])
    #     with tab1:
    #         render_study_tab(words)
    #     # ... остальные вкладки
    # else:
    #     # Приветственное сообщение
    #     pass


if __name__ == "__main__":
    main()
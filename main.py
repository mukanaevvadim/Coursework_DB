"""
EnglishCard - Приложение для изучения английского языка
Базовый файл-заготовка для курсовой работы
Студенту необходимо доработать этот файл в соответствии с заданием
"""

import streamlit as st
import psycopg2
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
    conn = psycopg2.connect(
        database=os.getenv("NAME_DB", "english_card"),
        host=os.getenv("HOST_DB", "localhost"),
        port=int(os.getenv("PORT_DB", 5432)),
        user=os.getenv("USER_DB", "postgres"),
        password=os.getenv("PASSWORD_DB", "postgres"),
    )
    return conn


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
            INSERT INTO common_words (russian_word, english_word)
            VALUES (%s, %s)
            ON CONFLICT (russian_word, english_word) DO NOTHING
        """
        cursor.executemany(insert_query, initial_words)
        conn.commit()
    except Exception as e:
        conn.rollback()
        print(f"Ошибка при создании таблиц: {e}")
        raise
    finally:
        cursor.close()


def login_user(conn, username):
    """
    Проверяет пользователя.
    Если пользователь существует, то возвращается его id.
    Если пользователь не существует, то создается новый пользователь,
    добавляется общие слова и возвращается его id.

    Args:
        conn: Подключение к БД;
        username: Имя пользователя.

    Returns:
        int: пользователь существует и при создании пользователя
        None: при ошибке

    """
    cursor = conn.cursor()

    # Проверка валидации имени пользователя
    username = username.strip()

    if not username.isalnum():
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
            return new_id_user
        else:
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
        list: список словарей в формате [{'id': 1, 'russian_word': 'красный',
        'english_word': 'red'}, ...]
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
    Если слово отсутствует - добавляет - возвращает True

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
    Обновляет статистику изучения слов одним запросом:
    - если строки еще нет, то создает(INSERT ... ON CONFLICT DO UPDATE);
    - если есть, то накапливает.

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
                correct_answers = learning_stats.correct_answers
                    + EXCLUDED.correct_answers,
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
                (SELECT COUNT(*)
                FROM user_words WHERE user_id=%s) as total_words,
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


def render_sidebar(conn):
    """
    Создает боковую панель с авторизацией
    - Поле для ввода имени
    - Кнопка входа
    - Приветствие после входа
    - Кнопка выхода

    Если пользователь не авторизован — показывает форму входа.
    После входа — приветствие и кнопку выхода.

    Args:
        conn: Подключение к БД;

    Returns:
        возвращает None
    """
    with st.sidebar:
        st.header("🙂 Профиль")
        if st.session_state.user_id is None:
            username = st.text_input("Введи имя", placeholder="Vadim")
            if st.button("Войти"):
                if username.strip():
                    id_user = login_user(conn, username)
                    if id_user:
                        st.session_state.user_id = id_user
                        st.session_state.username = username.strip()
                        st.rerun()
                    else:
                        st.error("Некорректное имя пользователя")
                else:
                    st.warning("Введи имя")
        else:
            st.success(f"🧠 Качает инглиш: {st.session_state.username}")
            if st.button("Выйти"):
                st.session_state.user_id = None
                st.session_state.username = None
                for key in (
                    "current_word",
                    "options",
                    "answered_correct",
                    "confirm_delete",
                ):
                    st.session_state.pop(key, None)
                st.rerun()


def render_study_tab(conn, words):
    """
    Вкладка изучения слов.
    Показывает слово на русском и 4 кнопки с вариантами перевода.
    После правильного ответа кнопки скрываются,
    показывается подтверждение и кнопка "Следующее слово".
    После неправильного ответа показывает предупреждение
    о неправильном ответе и предлагает пройти снова.
    После ответа обновляется статистика слова.

    Args:
        conn: Подключение  к БД;
        words: Список словарей пользователя
    """
    if not words:
        st.info("У тебя пока нет слов. Добавь слово во вкладке ➕")
        return
    valid_ids = {w["id"] for w in words}
    cw = st.session_state.get("current_word")
    if cw is not None and cw["id"] not in valid_ids:
        st.session_state.current_word = None
        st.session_state.options = None
        st.session_state.answered_correct = False
    if st.session_state.get("current_word") is None:
        st.session_state.current_word = random.choice(words)
        st.session_state.options = generate_options(
            st.session_state.current_word["english_word"], words
        )
    if st.session_state.get("answered_correct") is None:
        st.session_state.answered_correct = False
    current_word = st.session_state.current_word
    st.header("📖 Изучаем слова")
    st.subheader(f"Слово: {current_word['russian_word']}")
    st.write("Выбери перевод:")
    clicked = None
    if not st.session_state.answered_correct:
        cols = st.columns(4)
        for i, opt in enumerate(st.session_state.options):
            with cols[i]:
                if st.button(opt, key=f"btn_{i}", use_container_width=True):
                    clicked = opt

    if clicked is not None:
        is_correct = clicked == current_word["english_word"]
        update_stats(conn, st.session_state.user_id, current_word["id"], is_correct)
        if is_correct:
            st.session_state.answered_correct = True
            st.rerun()
        else:
            st.warning("💥 Неправильно! Попробуй снова.")

    if st.session_state.answered_correct:
        st.success("🎉 Молодец! Правильный ответ.")
        if st.button("Следующее слово"):
            st.session_state.current_word = None
            st.session_state.options = None
            st.session_state.answered_correct = False
            st.rerun()


def render_add_word_tab(conn, user_id, words):
    """
    Вкладка добавления нового слова.
    Форма:
    - Поле для ввода слова на русском;
    - Поле для ввода перевода;
    - Кнопка "Добавить слово";
    - Уведомление об успешном добавлении;
    - Показывает общее количество слов;
    - При дублировании слова выходит предупреждение.

    Args:
        conn: Подключение к БД;
        user_id: id пользователя;
        words: список словарей слов пользователя.
    """
    st.header("➕ Добавление слов")
    with st.form("add_word_form"):
        ru_word = st.text_input("Слово на русском", placeholder="красный")
        en_word = st.text_input("Перевод", placeholder="red")
        submitted = st.form_submit_button("Добавить слово")

    ru_word = ru_word.strip()
    en_word = en_word.strip()

    if submitted:
        if ru_word and en_word:
            add_word = add_personal_word(conn, user_id, ru_word, en_word)
            if add_word:
                st.toast(f"Всего слов: {len(words) + 1}", icon="📚")
                st.toast(f'Слово "{ru_word}" добавлено.', icon="✅")
                st.rerun()
            else:
                st.warning("Такое слово уже есть в твоём словаре")
        else:
            st.warning("Заполни оба поля")


def render_delete_word_tab(conn, user_id, words):
    """
    Вкладка удаления персонального слова:
        - Выпадающий список с персональными словами пользователя (ты-you);
        - Кнопка удаления "Удалить выбранное слово";
        - Подтверждение удаления;

    Args:
        conn: Подключение к БД;
        user_id: id пользователя;
        words: Список словарей пользователя.
    """
    if not words:
        st.info("У тебя пока нет слов. Добавь слово во вкладке ➕")
        return
    st.header("🗑️ Удаление слов")
    word = st.selectbox(
        "Выбери слово для удаления",
        options=words,
        format_func=lambda w: f"{w['russian_word']} - {w['english_word']}",
    )
    if "confirm_delete" not in st.session_state:
        st.session_state.confirm_delete = None

    if st.button("Удалить выбранное слово"):
        st.session_state.confirm_delete = word["id"]
    if st.session_state.confirm_delete is not None:
        if st.session_state.confirm_delete == word["id"]:
            st.write("Ты уверен, что хочешь удалить слово?")
            col_yes, col_no = st.columns(2)
            with col_yes:
                if st.button("Да", use_container_width=True):
                    deleted_id = st.session_state.confirm_delete
                    delete_personal_word(conn, user_id, deleted_id)
                    if (
                        st.session_state.get("current_word")
                        and st.session_state.current_word["id"] == deleted_id
                    ):
                        st.session_state.current_word = None
                        st.session_state.options = None
                        st.session_state.answered_correct = False

                    st.session_state.confirm_delete = None
                    st.toast("Слово удалено", icon="✅")
                    st.rerun()
            with col_no:
                if st.button("Нет", use_container_width=True):
                    st.session_state.confirm_delete = None
                    st.rerun()
        else:
            st.session_state.confirm_delete = None


def render_statistics_tab(conn, user_id):
    """
    Вкладка статистики слов.
    Показывает:
    * Статистика по всем словам:
        - Всего слов у пользователя;
        - Количество изученных слов;
        - Процент правильных ответов;
        - Количество попыток;
        - Правильные ответы.
    * Статистику по каждому слову:
        - Русское слово;
        - Перевод;
        - Правильные ответы;
        - Количество попыток;
        - Точность.

    Args:
        conn: Подключение к БД;
        user_id: id пользователя.
    """
    st.header("📊 Статистика")
    stats = get_statistics(conn, user_id)
    if stats is None:
        st.error("Не удалось получить статистику")
        return
    if stats["total_words"] == 0:
        st.info("""
            У тебя пока нет слов.
            Для получения статистики необходимо добавить слова во вкладке ➕,
            потом пройти вкладку изучение слов 📖
            """)
        return
    st.divider()
    st.subheader("📋 Статистика по всем словам")
    col1, col2, col3 = st.columns(3)
    col4, col5 = st.columns([1, 2])
    with col1:
        st.metric("📚 Всего слов у пользователя", stats["total_words"])
    with col2:
        st.metric("🎓 Изучено слов", stats["words_studied"])
    with col3:
        st.metric("🎯 Точность", f'{stats["accuracy"]}%')
    with col4:
        st.metric("🔄 Попыток", stats["total_attempts"])
    with col5:
        st.metric("🏆 Правильных ответов", stats["correct_answers"])
    st.divider()
    st.subheader("📋 Статистика по каждому слову")
    if not stats["words_stats"]:
        st.info("Ответов нет. Для получения статистики нужно пройти вкладку 📖")
        return
    st.dataframe(
        stats["words_stats"],
        column_config={
            "word_id": None,
            "russian_word": "Русское слово",
            "english_word": "Перевод",
            "correct_answers": "Правильные ответы",
            "total_attempts": "Количество попыток",
            "accuracy": "Точность",
        },
    )


def render_schema():
    """
    Отображает схему базы данных.
    Рисует связи между таблицами (users, common_words, user_words,
        learning_stats).
    """
    st.header("🗄️ Схема базы данных")
    schema = """
users (id, username, created_at)
 |─ 1:M ─▶ user_words (id, user_id, russian_word, english_word, created_at)
 |           |1:0..1
 |           ▼
 └─ 1:M ─▶ learning_stats (id, user_id, word_id, correct_answers,
                total_attempts, last_reviewed)

common_words (id, russian_word, english_word, created_at)
└── шаблон, копируется в user_words при регистрации
        """
    st.code(schema.strip(), language=None)


# ============================================================
# ГЛАВНАЯ ФУНКЦИЯ
# ============================================================


def main():
    """
    Главная функция приложения.
    Точка входа приложения.

    1. Инициализирует БД (conn один раз на сессию)
    2. Рисует сайдбар с авторизацией пользователя
    3. Для неавторизованных пользователей выходится приветственное сообщение
    4. Для авторизованных - вкладки:
    - изучение слов;
    - добавление новых слов;
    - удаление слов;
    - статистика обучения;
    - схема базы данных
    """
    load_dotenv()

    if "conn" not in st.session_state:
        st.session_state.conn = get_db_connection()
        init_database(st.session_state.conn)
    conn = st.session_state.conn
    if "user_id" not in st.session_state:
        st.session_state.user_id = None
    if "username" not in st.session_state:
        st.session_state.username = None

    st.title("📚 EnglishCard - Изучай английский с удовольствием!")
    render_sidebar(conn)

    if st.session_state.user_id:
        words = get_user_words(conn, st.session_state.user_id)
        tab1, tab2, tab3, tab4, tab5 = st.tabs(
            [
                "📖 Изучение",
                "➕ Добавить",
                "🗑️ Удалить",
                "📊 Статистика",
                "🗄️ Схема базы данных",
            ]
        )
        with tab1:
            render_study_tab(conn, words)
        with tab2:
            render_add_word_tab(conn, st.session_state.user_id, words)
        with tab3:
            render_delete_word_tab(conn, st.session_state.user_id, words)
        with tab4:
            render_statistics_tab(conn, st.session_state.user_id)
        with tab5:
            render_schema()
    else:
        st.write("Привет 👋")
        st.write("Давай попрактикуемся в английском языке...")
        st.markdown("""
        У тебя есть возможность использовать тренажёр как конструктор...
        - изучать слово 📖 ,
        - добавить слово ➕,
        - удалить слово 🗑️,
        - посмотреть статистику 📊,
        - посмотреть схему базы данных 🗄️.

        Ну что, начнём ⬇️

        Быстрей регистрируйся и погнали✨
        """)


if __name__ == "__main__":
    main()

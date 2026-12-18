"""Логин на schools.by + сбор оценок за текущую четверть."""
import requests
from bs4 import BeautifulSoup
from config import SCHOOLS_LOGIN, SCHOOLS_PASSWORD, BASE_URL, PUPIL_ID, CURRENT_QUARTER_ID


class SchoolsParser:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                          "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Referer": BASE_URL,
        })
        self.logged_in = False

    def login(self) -> bool:
        """Логин на schools.by. True — успех."""
        # 1. GET главной, берём csrfmiddlewaretoken
        r = self.session.get(f"{BASE_URL}/", timeout=15)
        soup = BeautifulSoup(r.text, "html.parser")
        csrf_input = soup.find("input", {"name": "csrfmiddlewaretoken"})
        if not csrf_input:
            return False

        # 2. POST на /login
        data = {
            "csrfmiddlewaretoken": csrf_input["value"],
            "username": SCHOOLS_LOGIN,
            "password": SCHOOLS_PASSWORD,
        }
        r = self.session.post("https://schools.by/login", data=data, timeout=15)

        # После успешного логина редирект на страницу pupil
        self.logged_in = "pupil" in r.url or "logout" in r.text
        return self.logged_in

    def fetch_marks(self, quarter_id: int = CURRENT_QUARTER_ID) -> list[dict]:
        """
        Собирает все оценки за четверть.
        Идём от текущей недели назад по prev_week_id, пока не дойдём до начала четверти.
        """
        if not self.logged_in:
            if not self.login():
                return []

        marks = []
        url = f"{BASE_URL}/pupil/{PUPIL_ID}/dnevnik/quarter/{quarter_id}"
        r = self.session.get(url, timeout=15)
        soup = BeautifulSoup(r.text, "html.parser")

        visited = set()
        while True:
            week_marks = self._extract_marks_from_page(soup)
            marks.extend(week_marks)

            # Ищем ссылку на предыдущую неделю
            prev_link = soup.find("a", id=lambda x: x and "db_period_prev_link" in x)
            if not prev_link:
                break
            prev_week = prev_link.get("prev_week_id")
            if not prev_week or prev_week in visited:
                break
            visited.add(prev_week)

            week_url = f"{BASE_URL}/pupil/{PUPIL_ID}/dnevnik/quarter/{quarter_id}/week/{prev_week}"
            r = self.session.get(week_url, timeout=15)
            soup = BeautifulSoup(r.text, "html.parser")

        return marks

    def _extract_marks_from_page(self, soup: BeautifulSoup) -> list[dict]:
        """Извлекает оценки с одной страницы (одна неделя)."""
        marks = []
        for day_div in soup.find_all("div", class_="db_day"):
            table = day_div.find("table", class_="db_table")
            if not table:
                continue
            table_id = table.get("id", "")
            date_part = table_id.replace("db_table_", "") if table_id else ""
            date_str = date_part.replace(".", "-") if date_part else "unknown"

            for tr in table.find_all("tr"):
                lesson_td = tr.find("td", class_="lesson")
                mark_td = tr.find("td", class_="mark")
                if not lesson_td or not mark_td:
                    continue

                span = lesson_td.find("span")
                if not span:
                    continue
                subject_raw = span.get_text(strip=True)
                # "1. Бел. яз." -> "Бел. яз."
                parts = subject_raw.split(".", 1)
                subject = parts[1].strip() if len(parts) > 1 else subject_raw
                if not subject:
                    continue

                strong = mark_td.find("strong")
                if not strong:
                    continue
                value = strong.get_text(strip=True)

                # Пустые и "н" (пропуск) игнорируем
                if not value or value == "н":
                    continue

                marks.append({
                    "subject": subject,
                    "value": value,
                    "date": date_str,
                })

        return marks
#требуются pip install requests==2.34.2 beautifulsoup4==4.15.0
#
from re import match, IGNORECASE
from requests import get
from bs4 import BeautifulSoup
import json

URL = "https://ahaslides.com/ru/blog/general-knowledge-quiz-questions-and-answers/"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"}

response = get(URL, headers=HEADERS)
qa_pairs = []
ques_ans=dict()
if response.status_code == 200:
    soup = BeautifulSoup(response.text, "html.parser")
    container = soup.find("article", class_="blog-rich-text")

    for br in container.find_all("br"): #меняю один отступ на другой, о дааааа, очень умно
        br.replace_with("\n")
        
    for block in container.find_all(["p", "h3", "h2"]):
        block.append("\n")
        
    all_text = container.get_text().replace("\xa0", " ")
    lines = [line.strip(' "‌') for line in all_text.split("\n") if line.strip()] #зато теперь могу нормально делить текст с сайта
    question = None

    for lin in lines:
        if match(r"^\d+\.", lin):
            question = lin
        elif match(r"^\s*Ответ\s*:", lin, IGNORECASE):
            if question:
                qa_pairs.append({question[3:].lstrip('. ') : lin[7:-1]})
                question = None # Обнуляю для следующего

else:
    print(f"Код ошибки: {response.status_code}")

#Чекаю
print(f"Парс удался у {len(qa_pairs)} пар\n")
for i in range(len(qa_pairs)-2):
    ques_ans.update(qa_pairs[i]|qa_pairs[i+1])
print(ques_ans)
with open("voprosi_viktorina.json","w", encoding="utf-8") as f:
    json.dump(ques_ans, f, ensure_ascii=False)


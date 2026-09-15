import json
import random
######msg.send("Это викторина! Я задаю вопрос, а ты на него отвечаешь.\n(Прости,  я только учусь, так что не могу понимать изменённые слова. Поэтому, пожалуйста, пиши в Именительном падеже единственного числа!")
##Тут кнопа  сделай, типо вернуться и перейти к игре
with open("voprosi_viktorina.json", "r", encoding="utf-8") as f:
	voprosi_otveti=json.load(f)
otveti=list(voprosi_otveti.values())
voprosi=list(voprosi_otveti.keys())
##Основная игра
def game_vict():
	##msg.send("q")
	pass
	
print(voprosi, otveti)
	
	
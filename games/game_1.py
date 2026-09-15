import json
from random import choice
##msg.send("Это викторина! Я задаю вопрос, а ты на него отвечаешь.
##\n(Прости,  я только учусь, так что не могу понимать изменённые слова. Поэтому, пожалуйста, пиши в Именительном падеже единственного числа!")

##кнопки  сделай, типо "вернуться" и "перейти к игре"
with open("voprosi_viktorina.json", "r", encoding="utf-8") as f:
	voprosi_otveti=json.load(f)
##Основная игра
def game_vict():
        vopros=choice(list(voprosi_otveti.keys()))
        otvet=voprosi_otveti[vopros] ##Всё это в str сделано, ответ пусть юз пишет в строковом формате
        #print(vopros,otvet)
        ##msg.send(f"{vopros}\nВаш ответ:")
        ##wait.user_answer()
##        if otvet==#Ввод пользователя:
##                ##msg.send("Правильно! Умничка)")
##                ##кнопки "Играть снова" и "В главное меню"
##        else:
##                ##msg.send(f"Неправильно!\nОтвет: {otvet}")
##                ##кнопки "Играть снова" и "В главное меню"
	
##К кнопкам "играть снова" и "перейти к игре" привяжи game_vict()
game_vict()
	
	

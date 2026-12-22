# klubnichka
<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Клубничка — Игровой клуб</title>
<style>
*{box-sizing:border-box}
body{
margin:0;
font-family:Arial,sans-serif;
background:#100817;
color:white;
text-align:center;
}
header{
padding:25px;
background:#1d0d24;
border-bottom:2px solid #ff286e;
}
h1{color:#ff397d;font-size:38px}
.subtitle{color:#d5a5bd}
main{padding:30px 15px}
.card{
max-width:420px;
margin:20px auto;
padding:25px;
background:#25132d;
border:1px solid #ff397d;
border-radius:18px;
}
input{
width:100%;
padding:14px;
margin:8px 0;
border-radius:9px;
border:1px solid #68405d;
background:#160d1c;
color:white;
}
button{
width:100%;
padding:14px;
margin-top:12px;
border:0;
border-radius:10px;
background:#ff286e;
color:white;
font-size:16px;
font-weight:bold;
}
button:hover{background:#d91658}
.small{color:#bd9bad;font-size:12px}
#cabinet{display:none}
</style>
</head>
<body>
<header>
<h1>🍓 КЛУБНИЧКА</h1>
<p class="subtitle">Добро пожаловать в игровой клуб!</p>
</header>

<main>
<div class="card" id="registration">
<h2>Создать аккаунт</h2>
<input id="username" placeholder="Придумай логин">
<input id="password" type="password" placeholder="Придумай пароль">
<button onclick="register()">Зарегистрироваться</button>
<p class="small">Демонстрационный проект без денежных ставок.</p>
</div>

<div class="card" id="cabinet">
<h2>Личный кабинет</h2>
<p id="welcome"></p>
<button onclick="logout()">Выйти</button>
</div>
</main>

<script>
function register(){
let u=document.getElementById('username').value.trim();
let p=document.getElementById('password').value;
if(!u || !p){
alert('Заполни оба поля');
return;
}
localStorage.setItem('club_user',u);
document.getElementById('welcome').textContent='Привет, '+u+'!';
document.getElementById('registration').style.display='none';
document.getElementById('cabinet').style.display='block';
}
function logout(){
localStorage.removeItem('club_user');
location.reload();
}
</script>
</body>
</html>

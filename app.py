from flask import Flask, request, jsonify, g, send_from_directory
from models import db, User, Ad
from flask_httpauth import HTTPBasicAuth
from datetime import datetime

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///ads.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

auth = HTTPBasicAuth()
db.init_app(app)

# Создание таблиц
with app.app_context():
    db.create_all()

@auth.verify_password
def verify_password(email, password):
    if not email or not password:
        return False
    user = User.query.filter_by(email=email).first()
    if user and user.check_password(password):
        g.current_user = user
        return True
    return False

@auth.error_handler
def auth_error():
    return jsonify({'error': 'Неверные учетные данные'}), 401

# Главная страница
@app.route('/')
def home():
    return jsonify({
        'message': 'API объявлений с системой прав',
        'endpoints': {
            'POST /register': 'Регистрация (email, password)',
            'GET /ads': 'Список всех объявлений (доступно всем)',
            'GET /ads/<id>': 'Получить одно объявление (доступно всем)',
            'POST /ads': 'Создать объявление (только авторизованные)',
            'PUT /ads/<id>': 'Обновить объявление (только владелец)',
            'DELETE /ads/<id>': 'Удалить объявление (только владелец)'
        }
    })

# Страница для тестирования API
@app.route('/test')
def test_page():
    return send_from_directory('templates', 'test_api.html')

# Регистрация пользователя
@app.route('/register', methods=['POST'])
def register():
    data = request.json
    
    if not data or not all(k in data for k in ('email', 'password')):
        return jsonify({'error': 'Необходимо указать email и password'}), 400
    
    if User.query.filter_by(email=data['email']).first():
        return jsonify({'error': 'Пользователь уже существует'}), 400
    
    user = User(email=data['email'])
    user.set_password(data['password'])
    
    db.session.add(user)
    db.session.commit()
    
    return jsonify({'message': 'Пользователь создан', 'user': user.to_dict()}), 201

# Получить все объявления (доступно всем)
@app.route('/ads', methods=['GET'])
def get_all_ads():
    ads = Ad.query.all()
    return jsonify([ad.to_dict() for ad in ads])

# Получить одно объявление (доступно всем)
@app.route('/ads/<int:ad_id>', methods=['GET'])
def get_ad(ad_id):
    ad = Ad.query.get(ad_id)
    if not ad:
        return jsonify({'error': 'Объявление не найдено'}), 404
    return jsonify(ad.to_dict())

# Создать объявление (только авторизованные)
@app.route('/ads', methods=['POST'])
@auth.login_required
def create_ad():
    data = request.json
    
    if not data or not all(k in data for k in ('title', 'description')):
        return jsonify({'error': 'Необходимо указать title и description'}), 400
    
    ad = Ad(
        title=data['title'],
        description=data['description'],
        owner_id=g.current_user.id
    )
    
    db.session.add(ad)
    db.session.commit()
    
    return jsonify(ad.to_dict()), 201

# Обновить объявление (только владелец)
@app.route('/ads/<int:ad_id>', methods=['PUT'])
@auth.login_required
def update_ad(ad_id):
    ad = Ad.query.get(ad_id)
    if not ad:
        return jsonify({'error': 'Объявление не найдено'}), 404
    
    if ad.owner_id != g.current_user.id:
        return jsonify({'error': 'Нет прав на редактирование этого объявления'}), 403
    
    data = request.json
    
    if 'title' in data:
        ad.title = data['title']
    if 'description' in data:
        ad.description = data['description']
    
    db.session.commit()
    
    return jsonify(ad.to_dict())

# Удалить объявление (только владелец)
@app.route('/ads/<int:ad_id>', methods=['DELETE'])
@auth.login_required
def delete_ad(ad_id):
    ad = Ad.query.get(ad_id)
    if not ad:
        return jsonify({'error': 'Объявление не найдено'}), 404
    
    if ad.owner_id != g.current_user.id:
        return jsonify({'error': 'Нет прав на удаление этого объявления'}), 403
    
    db.session.delete(ad)
    db.session.commit()
    
    return jsonify({'message': 'Объявление удалено'}), 200



if __name__ == '__main__':
    app.run(debug=True, port=5000)

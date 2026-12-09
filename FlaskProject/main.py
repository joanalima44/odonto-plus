from flask import Flask, request, jsonify, render_template, session, redirect, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

app = Flask(__name__)

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'secret123'

db = SQLAlchemy(app)


class Usuario(db.Model):
    __tablename__ = 'usuario'

    id = db.Column(db.Integer, primary_key=True)

    nome_consultorio = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    senha = db.Column(db.String(200), nullable=False)
    pacientes = db.relationship("Paciente")
    dentistas = db.relationship("Dentista")
    consultas = db.relationship("Consulta")

class Funcionario(db.Model):
    __tablename__ = "funcionario"

    id = db.Column(db.Integer, primary_key=True)

    nome = db.Column(db.String(100), nullable=False)
    cargo = db.Column(db.String(100))
    telefone = db.Column(db.String(30))
    email = db.Column(db.String(100), unique=True, nullable=False)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuario.id"), nullable=False)

class Dentista(db.Model):
    __tablename__ = "dentista"

    id = db.Column(db.Integer, primary_key=True)

    nome = db.Column(db.String(100), nullable=False)
    especialidade = db.Column(db.String(100))
    telefone = db.Column(db.String(30))
    email = db.Column(db.String(100), unique=True, nullable=False)
    consultas = db.relationship(
        "Consulta",
        backref="dentista",
        lazy=True,
        cascade="all, delete")
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuario.id"), nullable=False)

class Paciente(db.Model):
    __tablename__ = 'paciente'

    id = db.Column(db.Integer, primary_key=True)

    nome = db.Column(db.String(100), nullable=False)
    cpf = db.Column(db.String(20), nullable=False)
    nascimento = db.Column(db.String(20))
    telefone = db.Column(db.String(50))
    email = db.Column(db.String(100), nullable=False)
    observacoes = db.Column(db.Text)
    consultas = db.relationship(
        'Consulta',
        backref='paciente',
        lazy=True,
        cascade='all, delete'
    )
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuario.id"), nullable=False)

class Consulta(db.Model):
    __tablename__ = "consulta"

    id = db.Column(db.Integer, primary_key=True)

    data = db.Column(db.String(20), nullable=False)
    hora = db.Column(db.String(10), nullable=False)
    procedimento = db.Column(db.String(200))
    status = db.Column(db.String(30), default="Agendada")
    observacoes = db.Column(db.Text)
    paciente_id = db.Column(db.Integer, db.ForeignKey("paciente.id"))
    dentista_id = db.Column(db.Integer, db.ForeignKey("dentista.id"))
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuario.id"), nullable=False)


def usuario_logado():
    return 'usuario_id' in session


@app.route('/usuarios', methods=['POST'])
def criar_usuario():

    data = request.get_json(silent=True) or {}

    nome_consultorio = data.get('nome_consultorio', '').strip()
    email = data.get('email', '').strip().lower()
    senha = data.get('senha', '')

    if not nome_consultorio or not email or not senha:
        return {'msg': 'Preencha todos os campos!'}, 400

    if len(senha) < 6:
        return {'msg': 'A senha deve ter pelo menos 6 caracteres!'}, 400

    usuario_existente = Usuario.query.filter_by(email=email).first()

    if usuario_existente:
        return {'msg': 'Este email já está cadastrado!'}, 409

    senha_hash = generate_password_hash(senha)
    usuario = Usuario(
        nome_consultorio=nome_consultorio,
        email=email,
        senha=senha_hash
    )
    db.session.add(usuario)
    db.session.commit()

    return {'msg': 'Conta criada com sucesso!'}, 201


@app.route('/login', methods=['POST'])
def login():

    data = request.json

    usuario = Usuario.query.filter_by(
        email=data["email"]
    ).first()

    if usuario and check_password_hash(
        usuario.senha,
        data['senha']
    ):

        session['usuario_id'] = usuario.id
        session['usuario_nome'] = usuario.nome_consultorio

        return {
            'msg': 'Login feito com sucesso!'
        }, 200

    return {
        'msg': 'Usuário ou senha incorretos.'
    }, 401


@app.route('/logout')
def logout():

    session.clear()

    return redirect('/')

@app.route("/dentistas", methods=["POST"])
def criar_dentista():

    if not usuario_logado():
        return {
            "msg":"Faça login primeiro!"
        },401

    data = request.json
    dentista = Dentista(
        nome=data["nome"],
        especialidade=data["especialidade"],
        telefone=data["telefone"],
        email=data["email"],
        usuario_id=session["usuario_id"]
    )

    db.session.add(
        dentista
    )

    db.session.commit()

    return {
        "msg":"Dentista cadastrado com sucesso!"
    },201

@app.route("/cadastro_dentista")
def cadastro_dentista():

    if not usuario_logado():
        return redirect("/login_page")

    return render_template(
        "cadastro_dentista.html"
    )

@app.route("/editar_dentista/<int:id>")
def editar_dentista_page(id):

    if not usuario_logado():
        return redirect("/login_page")

    dentista = Dentista.query.filter_by(
        id=id,
        usuario_id=session["usuario_id"]
    ).first_or_404()

    return render_template(
        "editar_dentista.html",
        dentista=dentista
    )

@app.route("/editar_dentista/<int:id>", methods=["POST"])
def editar_dentista(id):

    if not usuario_logado():
        return {
            "msg":"Faça login primeiro!"
        },401

    dentista = Dentista.query.filter_by(
        id=id,
        usuario_id=session["usuario_id"]
    ).first_or_404()

    data = request.json
    dentista.nome = data["nome"]
    dentista.especialidade = data["especialidade"]
    dentista.telefone = data["telefone"]
    dentista.email = data["email"]

    db.session.commit()

    return {
        "msg":"Dentista atualizado com sucesso!"
    }

@app.route('/dentistas/<int:id>', methods=['DELETE'])
def deletar_dentista(id):

    dentista = Dentista.query.filter_by(
        id=id,
        usuario_id=session["usuario_id"]
    ).first_or_404()

    db.session.delete(dentista)

    db.session.commit()

    return {'msg': 'Dentista deletado com sucesso.'}

@app.route("/funcionarios", methods=["POST"])
def criar_funcionario():

    if not usuario_logado():
        return {
            "msg":"Faça login primeiro!"
        },401

    data = request.json

    funcionario = Funcionario(
        nome=data["nome"],
        cargo=data["cargo"],
        telefone=data["telefone"],
        email=data["email"],
        usuario_id=session["usuario_id"]
    )

    db.session.add(
        funcionario
    )

    db.session.commit()

    return {
        "msg":"Funcionário cadastrado com sucesso!"
    },201

@app.route("/cadastro_funcionario")
def cadastro_funcionario():

    if not usuario_logado():
        return redirect("/login_page")

    return render_template(
        "cadastro_funcionario.html"
    )

@app.route("/editar_funcionario/<int:id>")
def editar_funcionario_page(id):

    if not usuario_logado():
        return redirect("/login_page")

    funcionario = Funcionario.query.filter_by(
        id=id,
        usuario_id=session["usuario_id"]
    ).first_or_404()

    return render_template(
        "editar_funcionario.html",
        funcionario=funcionario
    )

@app.route("/editar_funcionario/<int:id>", methods=["POST"])
def editar_funcionario(id):

    if not usuario_logado():
        return {
            "msg":"Faça login primeiro!"
        },401

    funcionario = Funcionario.query.filter_by(
        id=id,
        usuario_id=session["usuario_id"]
    ).first_or_404()

    data = request.json

    funcionario.nome = data["nome"]
    funcionario.cargo = data["cargo"]
    funcionario.telefone = data["telefone"]
    funcionario.email = data["email"]

    db.session.commit()

    return {
        "msg":"Funcionário atualizado com sucesso!"
    }

@app.route('/funcionarios/<int:id>', methods=['DELETE'])
def deletar_funcionario(id):

    funcionario = Funcionario.query.filter_by(
        id=id,
        usuario_id=session["usuario_id"]
    ).first_or_404()

    db.session.delete(funcionario)

    db.session.commit()

    return {'msg': 'Funcionário deletado com sucesso.'}

@app.route('/pacientes', methods=['POST'])
def criar_paciente():

    if not usuario_logado():
        return {'msg': 'Faça login primeiro!'}, 401

    data = request.json

    usuario_id = session["usuario_id"]

    cpf = ''.join(filter(str.isdigit, data["cpf"]))
    email = data["email"].strip().lower()

    cpf_existente = Paciente.query.filter_by(
        cpf=cpf,
        usuario_id=usuario_id
    ).first()

    if cpf_existente:
        return {
            'msg': 'Este CPF já está cadastrado!'
        }, 409

    email_existente = Paciente.query.filter_by(
        email=email,
        usuario_id=usuario_id
    ).first()

    if email_existente:
        return {
            'msg': 'Este email já está cadastrado!'
        }, 409

    paciente = Paciente(
        nome=data["nome"].strip(),
        cpf=cpf,
        nascimento=data["nascimento"],
        telefone=data["telefone"],
        email=email,
        observacoes=data["observacoes"],
        usuario_id=usuario_id
    )

    db.session.add(paciente)
    db.session.commit()

    return {
        'msg': 'Paciente cadastrado com sucesso!'
    }, 201

@app.route('/cadastro_paciente')
def cadastro_paciente():

    if not usuario_logado():
        return redirect('/login_page')

    return render_template('cadastro_paciente.html')

@app.route('/editar_paciente/<int:id>')
def editar_paciente_page(id):

    paciente = Paciente.query.filter_by(
        id=id,
        usuario_id=session["usuario_id"]
    ).first_or_404()

    return render_template(
        'editar_paciente.html',
        paciente=paciente
    )

@app.route('/editar_paciente/<int:id>', methods=['POST'])
def editar_paciente(id):

    if not usuario_logado():
        return redirect('/login_page')

    paciente = Paciente.query.filter_by(
        id=id,
        usuario_id=session["usuario_id"]
    ).first_or_404()

    data = request.json

    paciente.nome = data["nome"]
    paciente.cpf = data["cpf"]
    paciente.nascimento = data["nascimento"]
    paciente.telefone = data["telefone"]
    paciente.email = data["email"]
    paciente.observacoes = data["observacoes"]

    db.session.commit()

    return {'msg': 'Paciente atualizado com sucesso!'}

@app.route('/pacientes/<int:id>', methods=['DELETE'])
def deletar_paciente(id):

    paciente = Paciente.query.filter_by(
        id=id,
        usuario_id=session["usuario_id"]
    ).first_or_404()

    db.session.delete(paciente)

    db.session.commit()

    return {'msg': 'Paciente deletado com sucesso.'}

@app.route('/api/pacientes')
def listar_pacientes():

    pacientes = Paciente.query.filter_by(

        usuario_id=session["usuario_id"]

    ).all()

    return jsonify([
        {
            "nome": p.nome,
            "cpf": p.cpf,
            "nascimento": p.nascimento,
            "telefone": p.telefone,
            "email": p.email,
            "observacoes": p.observacoes
        }
        for p in pacientes
    ])

@app.route('/consultas', methods=['POST'])
def criar_consulta():

    if not usuario_logado():
        return {'msg': 'Faça login primeiro!'}, 401

    data = request.json

    consulta_existente = Consulta.query.filter_by(
        usuario_id=session["usuario_id"],
        dentista_id=data['dentista_id'],
        data=data['data'],
        hora=data['hora']
    ).first()

    if consulta_existente:
        return {
            'msg': 'Este dentista já possui consulta nesse horário!'
        }, 400

    consulta = Consulta(
        data=data["data"],
        hora=data["hora"],
        procedimento=data["procedimento"],
        status=data.get("status", "Agendada"),
        observacoes=data.get("observacoes"),
        paciente_id=data["paciente_id"],
        dentista_id=data["dentista_id"],
        usuario_id=session["usuario_id"]
    )

    db.session.add(consulta)
    db.session.commit()

    return {'msg': 'Consulta marcada com sucesso!'}, 201

@app.route('/cadastro_consulta')
def registrar_consulta():

    if not usuario_logado():
        return redirect('/login_page')

    dentistas = Dentista.query.filter_by(
        usuario_id=session["usuario_id"]
    ).all()

    pacientes = Paciente.query.filter_by(
        usuario_id=session["usuario_id"]
    ).all()

    return render_template(
        "cadastro_consulta.html",
        dentistas=dentistas,
        pacientes=pacientes
    )

@app.route("/consultas/<int:id>", methods=["PUT"])
def editar_consulta(id):

    if not usuario_logado():
        return {
            "msg":"Faça login primeiro!"
        },401

    consulta = Consulta.query.filter_by(
        id=id,
        usuario_id=session["usuario_id"]
    ).first_or_404()

    data = request.json
    consulta.data = data["data"]
    consulta.hora = data["hora"]
    consulta.paciente_id = data["paciente_id"]
    consulta.dentista_id = data["dentista_id"]
    consulta.procedimento = data["procedimento"]
    consulta.status = data["status"]
    consulta.observacoes = data["observacoes"]

    db.session.commit()

    return {
        "msg":"Consulta atualizada com sucesso!"
    }

@app.route("/editar_consulta/<int:id>")
def editar_consulta_page(id):

    if not usuario_logado():
        return redirect("/login_page")

    consulta = Consulta.query.filter_by(
        id=id,
        usuario_id=session["usuario_id"]
    ).first_or_404()

    pacientes = Paciente.query.filter_by(
        usuario_id=session["usuario_id"]
    ).order_by(
        Paciente.nome
    ).all()

    dentistas = Dentista.query.filter_by(
        usuario_id=session["usuario_id"]
    ).order_by(
        Dentista.nome
    ).all()

    return render_template(
        "editar_consulta.html",
        consulta=consulta,
        pacientes=pacientes,
        dentistas=dentistas
    )

@app.route("/consultas/<int:id>", methods=["DELETE"])
def deletar_consulta(id):

    consulta = Consulta.query.filter_by(
        id=id,
        usuario_id=session["usuario_id"]
    ).first_or_404()

    db.session.delete(consulta)

    db.session.commit()

    return {"msg":"Consulta removida com sucesso."}

@app.route("/api/consultas")
def listar_consultas():

    consultas = Consulta.query.filter_by(
        usuario_id=session["usuario_id"]
    ).all()

    return jsonify([
        {
            "id":c.id,
            "data":c.data,
            "hora":c.hora,
            "paciente":c.paciente.nome,
            "dentista":c.dentista.nome,
            "status":c.status
        }
        for c in consultas
    ])

@app.route("/imagens/<arquivo>")
def imagens(arquivo):

    return send_from_directory("templates", arquivo)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/login_page')
def login_page():
    return render_template('login.html')

@app.route('/cadastro')
def cadastro_page():
    return render_template('cadastro.html')

@app.route("/dashboard")
def dashboard():

    if not usuario_logado():
        return redirect("/login_page")

    total_pacientes = Paciente.query.filter_by(
        usuario_id=session["usuario_id"]
    ).count()
    total_consultas = Consulta.query.filter_by(
        usuario_id=session["usuario_id"]
    ).count()

    hoje = datetime.now().strftime("%Y-%m-%d")

    consultas_hoje = Consulta.query.filter_by(
        usuario_id=session["usuario_id"],
        data=hoje
    ).order_by(
        Consulta.hora
    ).all()

    return render_template(
        "dashboard.html",
        pacientes=total_pacientes,
        consultas=total_consultas,
        consultas_hoje=consultas_hoje
    )

@app.route('/pacientes')
def pacientes():

    if not usuario_logado():
        return redirect('/login_page')

    pacientes = Paciente.query.filter_by(
        usuario_id=session["usuario_id"]
    ).all()

    return render_template(
        'pacientes.html',
        pacientes=pacientes
    )

@app.route('/paciente/<int:id>')
def paciente_detalhes(id):

    if not usuario_logado():
        return redirect('/login_page')

    paciente = Paciente.query.filter_by(
        id=id,
        usuario_id=session["usuario_id"]
    ).first_or_404()

    consultas = Consulta.query.filter_by(
        paciente_id=id,
        usuario_id=session["usuario_id"]
    ).all()

    consultas = Consulta.query.filter_by(
        paciente_id=id
    ).all()

    return render_template(
        'paciente.html',
        paciente=paciente,
        consultas=consultas
    )

@app.route("/consulta/<int:id>")
def consulta_detalhes(id):

    if not usuario_logado():
        return redirect("/login_page")

    consulta = Consulta.query.filter_by(
        id=id,
        usuario_id=session["usuario_id"]
    ).first_or_404()

    historico = Consulta.query.filter_by(
        paciente_id=consulta.paciente_id,
        usuario_id=session["usuario_id"]
    ).order_by(
        Consulta.data.desc(),
        Consulta.hora.desc()
    ).all()

    return render_template(
        "consulta.html",
        consulta=consulta,
        historico=historico
    )

@app.route("/consultas_page")
def consultas_page():

    if not usuario_logado():

        return redirect("/login_page")

    consultas = Consulta.query.filter_by(
        usuario_id=session["usuario_id"]
    ).order_by(
        Consulta.data,
        Consulta.hora
    ).all()

    return render_template(
        "consultas.html",
        consultas=consultas
    )

@app.route("/equipe")
def equipe():

    if not usuario_logado():
        return redirect("/login_page")

    dentistas = Dentista.query.filter_by(
        usuario_id=session["usuario_id"]
    ).order_by(
        Dentista.nome
    ).all()

    funcionarios = Funcionario.query.filter_by(
        usuario_id=session["usuario_id"]
    ).order_by(
        Funcionario.nome
    ).all()

    return render_template(
        "equipe.html",
        dentistas=dentistas,
        funcionarios=funcionarios
    )


if __name__ == '__main__':

    with app.app_context():
        db.create_all()

    app.run(debug=True)
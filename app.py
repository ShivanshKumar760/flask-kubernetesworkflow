import os 
import time
from flask import Flask , jsonify , request 
from flask_sqlalchemy import SQLAlchemy 

app = Flask(__name__)

# app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL") or (
#     "postgresql://{}:{}@{}:{}/{}".format(
#         os.getenv("DB_USER","todo"),
#         os.getenv("DB_PASSWORD","todo"),
#         os.getenv("DB_HOST","localhost"),
#         os.getenv("DB_PORT","5432"),
#         os.getenv("DB_NAME","todos")
#     )
# )

app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL") or (
    "postgresql+psycopg://{}:{}@{}:{}/{}".format(  # Changed to postgresql+psycopg://
        os.getenv("DB_USER", "todo"),
        os.getenv("DB_PASSWORD", "todo"),
        os.getenv("DB_HOST", "localhost"),
        os.getenv("DB_PORT", "5432"),
        os.getenv("DB_NAME", "todos")
    )
)

db=SQLAlchemy(app)

class Todo(db.Model):
    id = db.Column(db.Integer,primary_key=True)
    title = db.Column(db.String(200),nullable=False)
    description = db.Column(db.Text,default="")
    completed = db.Column(db.Boolean,default=False)

    def to_dict(self):
        return {
            "id":self.id,
            "title":self.title,
            "description":self.description,
            "completed":self.completed
        }

with app.app_context():
    for attempt in range(30):
        try:
            db.create_all()
            break
        except Exception as exc:
            print(f"Database not ready, retrying: {exc}",flush=True)
            time.sleep(2)
    else:
        raise RuntimeError("Could not connect to database")

@app.errorhandler(404)
def not_found(e):
    return jsonify({"error":"not found"}), 404

@app.route("/")
def index():
    return jsonify({"service":"todo-api","hostname":os.getenv("HOSTNAME","unknown")})

@app.route("/health")
def health():
    return jsonify({"status":"ok"})

@app.route("/todos",methods=["GET"])
def get_todos():
    todos = Todo.query.all()
    return jsonify([t.to_dict() for t in todos])


@app.route("/todos/<int:todo_id>",methods=["GET"])
def get_todo(todo_id):
    todo = db.get_or_404(Todo,todo_id)
    return jsonify(todo.to_dict())

@app.route("/todos",methods=["POST"])
def create_todo():
    data = request.get_json(silent=True)
    if not data or not data.get("title"):
        return jsonify({"error":"title is required"}),400
    todo = Todo(
        title = data.get("title"),
        description = data.get("description",""),
        completed = data.get("completed",False)
    )
    db.session.add(todo)
    db.session.commit()
    return jsonify(todo.to_dict()) , 201


@app.route("/todos/<int:todo_id>",methods=["PUT","PATCH"])
def update_todo(todo_id):
    todo = db.get_or_404(Todo,todo_id)
    data = request.get_json(silent=True) or {}

    todo.title = data.get("title",todo.title)
    todo.description = data.get("description",todo.description)
    todo.completed = data.get("completed",todo.completed)
    db.session.commit()
    return jsonify(todo.to_dict())

@app.route("/todos/<int:todo_id>",methods=["DELETE"])
def delete_todo(todo_id):
    todo = db.get_or_404(Todo,todo_id)
    db.session.delete(todo)
    db.session.commit()
    return jsonify({"message":f"todo {todo_id} deleted"})

if __name__ == "__main__":
    print("Server is starting!!!")
    app.run(host="0.0.0.0",port=5001,debug=True)
from app import create_app, start_scheduler

app = create_app()

if __name__ == "__main__":
    start_scheduler(app)
    app.run(debug=True, use_reloader=False)

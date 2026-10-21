"""Development entry point. For a classroom demo, bind only to localhost."""
from airticket import create_app
app=create_app()
if __name__=='__main__':
    app.run(host='127.0.0.1',port=5001,debug=False)

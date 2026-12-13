import os, sqlite3
from pathlib import Path
from datetime import date
import requests
from dotenv import load_dotenv
from flask import Flask, g, render_template, request
load_dotenv(); BASE=Path(__file__).parent; DB=BASE/'instance'/'learning.db'
app=Flask(__name__); app.secret_key=os.getenv('SECRET_KEY','dev-key-change-me')
LESSONS=[{'title':'স্বরবর্ণ ও ব্যঞ্জনবর্ণ','level':'Beginner','body':'বাংলা বর্ণমালায় স্বরবর্ণ ও ব্যঞ্জনবর্ণ রয়েছে।','examples':['অ — অজগর','আ — আম','ক — কলম']},{'title':'বিশেষ্য ও সর্বনাম','level':'Beginner','body':'নাম বোঝালে বিশেষ্য; বিশেষ্যের পরিবর্তে ব্যবহৃত পদ সর্বনাম।','examples':['রহিম পড়ে। (বিশেষ্য)','সে পড়ে। (সর্বনাম)']},{'title':'ক্রিয়া ও কাল','level':'Intermediate','body':'কাজ করা বা হওয়া বোঝায় ক্রিয়া। কাল কাজের সময় নির্দেশ করে।','examples':['আমি লিখি — বর্তমান','আমি লিখেছিলাম — অতীত','আমি লিখব — ভবিষ্যৎ']},{'title':'বাক্য গঠন','level':'Intermediate','body':'বাংলা বাক্যে সাধারণত কর্তা + কর্ম + ক্রিয়া বিন্যাস দেখা যায়।','examples':['আমি ভাত খাই।','তারা ফুটবল খেলে।']}]
def db():
 if 'db' not in g:
  DB.parent.mkdir(exist_ok=True);g.db=sqlite3.connect(DB);g.db.row_factory=sqlite3.Row;g.db.execute('CREATE TABLE IF NOT EXISTS activity(id INTEGER PRIMARY KEY,kind TEXT,prompt TEXT,response TEXT,created_at TEXT DEFAULT CURRENT_TIMESTAMP)');g.db.commit()
 return g.db
@app.teardown_appcontext
def close(_):
 d=g.pop('db',None)
 if d:d.close()
def tutor_answer(q):
 key=os.getenv('AI_API_KEY','').strip()
 if not key:return 'স্থানীয় সহায়তা: প্রশ্নটি ভালো। বিশেষ্য, সর্বনাম, ক্রিয়া বা বাক্য গঠনের নিয়ম উদাহরণসহ পড়ো। পূর্ণ AI উত্তরের জন্য .env ফাইলে AI_API_KEY যোগ করো.'
 try:
  r=requests.post(os.getenv('AI_BASE_URL','https://api.openai.com/v1').rstrip('/')+'/chat/completions',headers={'Authorization':'Bearer '+key},json={'model':os.getenv('AI_MODEL','gpt-4o-mini'),'messages':[{'role':'system','content':'তুমি একজন বাংলা ভাষা শিক্ষক। সহজ বাংলায় ব্যাকরণ বুঝিয়ে উদাহরণ দাও।'},{'role':'user','content':q}],'temperature':0.4},timeout=30);r.raise_for_status();return r.json()['choices'][0]['message']['content']
 except requests.RequestException:return 'AI সার্ভিসে সংযোগ করা যাচ্ছে না। পরে আবার চেষ্টা করো।'
@app.route('/')
def home():
 d=db();return render_template('index.html',lessons=LESSONS,total=d.execute('select count(*) from activity').fetchone()[0],today=d.execute('select count(*) from activity where date(created_at)=?',(date.today().isoformat(),)).fetchone()[0],recent=d.execute('select * from activity order by id desc limit 5').fetchall())
@app.route('/lesson/<int:i>')
def lesson(i):
 if i<0 or i>=len(LESSONS):return 'Lesson not found',404
 return render_template('lesson.html',lesson=LESSONS[i])
@app.route('/practice',methods=['GET','POST'])
def practice():
 feedback=None;prompt='“আমি প্রতিদিন বাংলা ___।” উপযুক্ত ক্রিয়া দিয়ে বাক্যটি সম্পূর্ণ করো।'
 if request.method=='POST':
  ans=request.form.get('answer','').strip();feedback='চমৎকার! সঠিক উত্তর।' if ans.rstrip('।.')=='পড়ি' else 'ভালো চেষ্টা। একটি নমুনা উত্তর: পড়ি।'
  d=db();d.execute('insert into activity(kind,prompt,response) values(?,?,?)',('Practice',prompt,ans+' — '+feedback));d.commit()
 return render_template('practice.html',prompt=prompt,feedback=feedback)
@app.route('/tutor',methods=['GET','POST'])
def tutor():
 answer=None;question=''
 if request.method=='POST':
  question=request.form.get('question','').strip();answer=tutor_answer(question) if question else 'প্রশ্ন লিখে পাঠাও।'
  d=db();d.execute('insert into activity(kind,prompt,response) values(?,?,?)',('AI Tutor',question,answer));d.commit()
 return render_template('tutor.html',answer=answer,question=question)
@app.route('/history')
def history():return render_template('history.html',rows=db().execute('select * from activity order by id desc limit 100').fetchall())
if __name__=='__main__':app.run(debug=True)

from flask import Flask, render_template, request, redirect, url_for, session, flash, Response
import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash
import csv
import io

app = Flask(__name__)
app.secret_key = "student_prediction_system_2026"

# --- Database Connection ---
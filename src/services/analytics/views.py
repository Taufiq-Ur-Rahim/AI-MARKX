
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import logger
from django.db import models
from django.http import HttpResponse
from django.shortcuts import render

from src.services.ml.models import Customer, ModelArtifact
import traceback
import sys


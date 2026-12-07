from django.urls import path

from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('hot/', views.hot, name='hot'),
    path('tag/<str:tag_name>/', views.tag, name='tag'),
    path('question/<int:question_id>/', views.question, name='question'),
    path('ask/', views.ask, name='ask'),
    path('search/', views.search, name='search'),
    # AJAX
    path('question/vote/', views.question_vote, name='question_vote'),
    path('answer/vote/', views.answer_vote, name='answer_vote'),
    path('answer/correct/', views.answer_correct, name='answer_correct'),
    path('answer/<int:answer_id>/card/', views.answer_card, name='answer_card'),
    path('search/suggest/', views.search_suggest, name='search_suggest'),
    path('centrifugo/token/', views.centrifugo_token, name='centrifugo_token'),
]

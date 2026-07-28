package com.mathan.worldcup.redux.ai

import com.mathan.worldcup.redux.Action

sealed class AiAction : Action {
    data class AskQuestion(val question: String) : AiAction()
    data class AskWithFile(val question: String) : AiAction()
    data class AnswerToken(val token: String) : AiAction()
    object StreamCompleted : AiAction()

    data class AttachFile(val name: String, val bytes: ByteArray, val mime: String) : AiAction()
    object ClearFile : AiAction()

    open class ClearAnswer : AiAction()
    data class Error(val message: String) : AiAction()
}

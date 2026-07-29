package com.mathan.worldcup.redux.chef

import com.mathan.worldcup.redux.Action

sealed class ChefAction : Action {
    /** Ask with typed ingredients and/or the attached image. */
    data class Cook(val question: String) : ChefAction()
    data class AnswerToken(val token: String) : ChefAction()
    object StreamCompleted : ChefAction()

    data class AttachImage(val name: String, val bytes: ByteArray, val mime: String) : ChefAction()
    object ClearImage : ChefAction()

    object ClearAnswer : ChefAction()
    data class Error(val message: String) : ChefAction()
}

package com.mathan.worldcup.redux.chef

import com.mathan.worldcup.redux.Reducer
import com.mathan.worldcup.redux.State

data class ChefState(
    val answer: String = "",
    val isLoading: Boolean = false,
    val error: String? = null,
    val imageName: String? = null,
    val imageBytes: ByteArray? = null,
    val imageMime: String? = null
) : State

val chefReducer: Reducer<ChefState> = { state, action ->
    when (action) {
        is ChefAction.Cook -> state.copy(isLoading = true, error = null, answer = "")
        is ChefAction.AnswerToken -> state.copy(answer = state.answer + action.token)
        is ChefAction.StreamCompleted -> state.copy(isLoading = false)
        is ChefAction.Error -> state.copy(isLoading = false, error = action.message)
        is ChefAction.ClearAnswer -> state.copy(answer = "")
        is ChefAction.AttachImage -> state.copy(
            imageName = action.name,
            imageBytes = action.bytes,
            imageMime = action.mime,
            error = null
        )
        is ChefAction.ClearImage -> state.copy(
            imageName = null,
            imageBytes = null,
            imageMime = null
        )
        else -> state
    }
}

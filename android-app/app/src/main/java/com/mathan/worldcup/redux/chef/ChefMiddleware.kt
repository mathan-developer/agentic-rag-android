package com.mathan.worldcup.redux.chef

import com.mathan.worldcup.data.repository.AiRepository
import com.mathan.worldcup.redux.Action
import com.mathan.worldcup.redux.Middleware
import com.mathan.worldcup.redux.Store

class ChefMiddleware(private val repository: AiRepository) : Middleware<ChefState> {
    override suspend fun process(state: ChefState, action: Action, store: Store<ChefState>) {
        when (action) {
            is ChefAction.Cook -> {
                try {
                    repository.cookStream(
                        question = action.question,
                        imageBytes = state.imageBytes,
                        imageMime = state.imageMime,
                        imageName = state.imageName
                    ).collect { token ->
                        store.dispatch(ChefAction.AnswerToken(token))
                    }
                    store.dispatch(ChefAction.StreamCompleted)
                } catch (e: Exception) {
                    store.dispatch(ChefAction.Error(e.message ?: "Unknown Error"))
                }
            }
        }
    }
}

package com.mathan.worldcup.viewmodel

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.mathan.worldcup.data.repository.AiRepository
import com.mathan.worldcup.redux.Store
import com.mathan.worldcup.redux.chef.ChefAction
import com.mathan.worldcup.redux.chef.ChefMiddleware
import com.mathan.worldcup.redux.chef.ChefState
import com.mathan.worldcup.redux.chef.chefReducer
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.launch
import javax.inject.Inject

@HiltViewModel
class ChefViewModel @Inject constructor(
    repository: AiRepository
) : ViewModel() {

    private val store = Store(
        initialState = ChefState(),
        reducer = chefReducer,
        middlewares = listOf(ChefMiddleware(repository))
    )

    val state: StateFlow<ChefState> = store.state

    fun dispatch(action: ChefAction) {
        viewModelScope.launch(Dispatchers.IO) {
            store.dispatch(action)
        }
    }
}

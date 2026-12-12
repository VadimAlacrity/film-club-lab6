"use strict";

const proposal = document.querySelector("#proposal");
const ballot = document.querySelector("#vote");
const filmsSelect = ballot.elements.film;
const voteButton = ballot.querySelector("button");
const results = document.querySelector("#results");
const empty = document.querySelector("#empty");
const status = document.querySelector("#status");
const refresh = document.querySelector("#refresh");

async function api(path, body) {
  const options = body === undefined ? { cache: "no-store" } : {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  };
  const response = await fetch("/api/films" + path, options);
  if (!response.ok) {
    const { detail } = await response.json().catch(() => ({}));
    throw new Error(typeof detail === "string" ? detail : "Проверьте введённые данные или повторите запрос.");
  }
  if (response.status !== 204) return response.json();
}

async function loadFilms() {
  const films = await api("");
  const selected = filmsSelect.value;
  filmsSelect.replaceChildren(...films.map(film => new Option(film.title, film.id)));
  if (films.some(film => String(film.id) === selected)) filmsSelect.value = selected;
  voteButton.disabled = films.length === 0;
  empty.hidden = films.length !== 0;
  results.replaceChildren(...films.map(film => {
    const item = document.createElement("li");
    const count = document.createElement("strong");
    count.textContent = String(film.votes);
    count.setAttribute("aria-label", "Голосов: " + film.votes);
    item.append(film.title, count);
    return item;
  }));
}

async function updateResults(message = "") {
  try {
    await loadFilms();
    status.textContent = message;
  } catch {
    status.textContent = message + (message ? " " : "") + "Не удалось загрузить результаты.";
  }
}

function handleForm(form, path, body, message) {
  form.addEventListener("submit", async event => {
    event.preventDefault();
    const button = form.querySelector("button");
    button.disabled = true;
    try {
      await api(path(), body());
      form.querySelector("input").value = "";
      await updateResults(message);
    } catch (error) {
      status.textContent = error.message;
    } finally {
      button.disabled = form === ballot && !filmsSelect.options.length;
    }
  });
}

handleForm(proposal, () => "", () => ({ title: proposal.elements.title.value }), "Фильм добавлен.");
handleForm(ballot, () => "/" + filmsSelect.value + "/votes", () => ({ voter: ballot.elements.voter.value }), "Голос принят.");
refresh.addEventListener("click", () => updateResults());
void updateResults();

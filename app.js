const state = {
  books: [],
  members: [],
  loans: [],
};

const api = {
  async get(path) {
    const response = await fetch(path);
    return response.json();
  },
  async send(path, method, body) {
    const response = await fetch(path, {
      method,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.error || "Request failed");
    }
    return data;
  },
};

function toast(message) {
  const element = document.querySelector("#toast");
  element.textContent = message;
  element.hidden = false;
  setTimeout(() => {
    element.hidden = true;
  }, 2600);
}

function formData(form) {
  return Object.fromEntries(new FormData(form).entries());
}

async function refresh() {
  const [books, members, loans] = await Promise.all([
    api.get("/api/books"),
    api.get("/api/members"),
    api.get("/api/loans"),
  ]);
  state.books = books;
  state.members = members;
  state.loans = loans;
  render();
}

function render() {
  renderStats();
  renderBooks();
  renderMembers();
  renderLoans();
  renderLoanOptions();
}

function renderStats() {
  document.querySelector("#bookCount").textContent = state.books.length;
  document.querySelector("#memberCount").textContent = state.members.length;
  document.querySelector("#loanCount").textContent = state.loans.filter((loan) => !loan.returned_at).length;
}

function renderBooks() {
  const search = document.querySelector("#bookSearch").value.toLowerCase();
  const rows = state.books
    .filter((book) => `${book.title} ${book.author} ${book.category}`.toLowerCase().includes(search))
    .map((book) => {
      const availableClass = book.available > 0 ? "pill" : "pill empty";
      return `
        <tr>
          <td><strong>${escapeHtml(book.title)}</strong></td>
          <td>${escapeHtml(book.author)}</td>
          <td>${escapeHtml(book.category || "-")}</td>
          <td>${escapeHtml(book.isbn || "-")}</td>
          <td><span class="${availableClass}">${book.available}/${book.quantity}</span></td>
          <td><button class="danger" data-delete-book="${book.id}">Delete</button></td>
        </tr>
      `;
    })
    .join("");
  document.querySelector("#booksTable").innerHTML = rows || tableEmpty("No books found", 6);
}

function renderMembers() {
  document.querySelector("#membersList").innerHTML = state.members
    .map((member) => `
      <article class="item">
        <div>
          <strong>${escapeHtml(member.name)}</strong>
          <small>${escapeHtml(member.email || "No email")} · ${escapeHtml(member.phone || "No phone")}</small>
        </div>
        <button class="danger" data-delete-member="${member.id}">Delete</button>
      </article>
    `)
    .join("") || emptyItem("No members yet");
}

function renderLoans() {
  document.querySelector("#loansList").innerHTML = state.loans
    .map((loan) => {
      const returned = Boolean(loan.returned_at);
      return `
        <article class="item">
          <div>
            <strong>${escapeHtml(loan.book_title)}</strong>
            <small>${escapeHtml(loan.member_name)} · Due ${escapeHtml(loan.due_at)}</small>
          </div>
          <div class="item-actions">
            ${returned
              ? `<span class="pill">Returned ${escapeHtml(loan.returned_at)}</span>`
              : `<button class="secondary" data-return-loan="${loan.id}">Return</button>`}
          </div>
        </article>
      `;
    })
    .join("") || emptyItem("No loans yet");
}

function renderLoanOptions() {
  const bookSelect = document.querySelector("[name='book_id']");
  const memberSelect = document.querySelector("[name='member_id']");
  bookSelect.innerHTML = `<option value="">Select available book</option>` + state.books
    .filter((book) => book.available > 0)
    .map((book) => `<option value="${book.id}">${escapeHtml(book.title)} (${book.available} left)</option>`)
    .join("");
  memberSelect.innerHTML = `<option value="">Select member</option>` + state.members
    .map((member) => `<option value="${member.id}">${escapeHtml(member.name)}</option>`)
    .join("");
}

function tableEmpty(message, colspan) {
  return `<tr><td colspan="${colspan}">${message}</td></tr>`;
}

function emptyItem(message) {
  return `<article class="item"><small>${message}</small></article>`;
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function setDefaultDueDate() {
  const date = new Date();
  date.setDate(date.getDate() + 14);
  document.querySelector("[name='due_at']").value = date.toISOString().slice(0, 10);
}

document.querySelector("#bookForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    await api.send("/api/books", "POST", formData(event.target));
    event.target.reset();
    event.target.quantity.value = 1;
    toast("Book added");
    refresh();
  } catch (error) {
    toast(error.message);
  }
});

document.querySelector("#memberForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    await api.send("/api/members", "POST", formData(event.target));
    event.target.reset();
    toast("Member added");
    refresh();
  } catch (error) {
    toast(error.message);
  }
});

document.querySelector("#loanForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    await api.send("/api/loans", "POST", formData(event.target));
    event.target.reset();
    setDefaultDueDate();
    toast("Book issued");
    refresh();
  } catch (error) {
    toast(error.message);
  }
});

document.querySelector("#bookSearch").addEventListener("input", renderBooks);

document.addEventListener("click", async (event) => {
  const bookId = event.target.dataset.deleteBook;
  const memberId = event.target.dataset.deleteMember;
  const loanId = event.target.dataset.returnLoan;
  try {
    if (bookId) {
      await api.send(`/api/books/${bookId}`, "DELETE", {});
      toast("Book deleted");
      refresh();
    }
    if (memberId) {
      await api.send(`/api/members/${memberId}`, "DELETE", {});
      toast("Member deleted");
      refresh();
    }
    if (loanId) {
      await api.send(`/api/loans/${loanId}/return`, "PUT", {});
      toast("Book returned");
      refresh();
    }
  } catch (error) {
    toast(error.message);
  }
});

setDefaultDueDate();
refresh();

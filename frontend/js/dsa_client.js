// Client-side DSA Structures mirroring the C++ & Python Engine

export class DLLNode {
  constructor(question) {
    this.question = question;
    this.prev = null;
    this.next = null;
  }
}

export class DoublyLinkedList {
  constructor() {
    this.head = null;
    this.tail = null;
    this.count = 0;
  }

  append(question) {
    const node = new DLLNode(question);
    if (!this.head) {
      this.head = this.tail = node;
    } else {
      this.tail.next = node;
      node.prev = this.tail;
      this.tail = node;
    }
    this.count++;
    return node;
  }

  toArray() {
    const out = [];
    let curr = this.head;
    while (curr) {
      out.push(curr.question);
      curr = curr.next;
    }
    return out;
  }
}

export class UndoStack {
  constructor() {
    this.items = [];
  }
  push(entry) {
    this.items.push(entry);
  }
  pop() {
    return this.items.length ? this.items.pop() : null;
  }
  peek() {
    return this.items.length ? this.items[this.items.length - 1] : null;
  }
  size() {
    return this.items.length;
  }
}

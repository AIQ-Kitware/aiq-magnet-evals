const decks = ['technical', 'who', 'what', 'why'];

async function build() {
    const requested = process.argv.slice(2);
    const names = requested.length ? requested : decks;
    for (const name of names) {
        if (!decks.includes(name)) {
            throw new Error('Unknown deck ' + name + '. Choose from ' + decks.join(', ') + '.');
        }
        await require('./decks/' + name + '.cjs')();
    }
}

build().catch(error => {
    console.error(error);
    process.exitCode = 1;
});

const fs = require('node:fs');
const path = require('node:path');
const PptxGenJS = require('pptxgenjs');

const C = {
    bg: 'F7F8F6', white: 'FFFFFF', ink: '172B38', muted: '496172',
    border: 'DCE5E5', blue: '315B8F', blueLight: 'E4ECF8',
    teal: '087477', tealLight: 'D7EFEB', dark: '102834',
    darkPanel: '193C49', cyan: '91E2D6', light: 'D6E9EE',
};
const FONT = 'Liberation Sans';
const MONO = 'Liberation Mono';
const REPO = 'https://github.com/AIQ-Kitware/aiq-magnet-evals';
const LEFT = 0.62;
const WIDTH = 12.09;

function makeDeck({title, subject, filename}) {
    const deck = new PptxGenJS();
    deck.layout = 'LAYOUT_WIDE';
    deck.author = 'aiq-magnet-evals';
    deck.title = title;
    deck.subject = subject;
    deck.lang = 'en-US';

    function text(slide, value, x, y, w, h, options = {}) {
        slide.addText(value, {
            x, y, w, h, fontFace: FONT, fontSize: 19, color: C.ink,
            margin: 0, valign: 'mid', ...options,
        });
    }

    function rectangle(slide, x, y, w, h, fill, border = fill) {
        slide.addShape(deck.ShapeType.rect, {
            x, y, w, h, fill: {color: fill}, line: {color: border, width: 0.8},
        });
    }

    function arrow(slide, x1, x2, y, color = C.teal) {
        slide.addShape(deck.ShapeType.line, {
            x: x1, y, w: x2 - x1, h: 0, line: {color, width: 1.5, endArrowType: 'triangle'},
        });
    }

    function slide(title, subtitle) {
        const page = deck.addSlide();
        page.background = {color: C.bg};
        text(page, title, LEFT, 0.66, WIDTH, 0.72, {fontSize: 34, bold: true});
        text(page, subtitle, LEFT, 1.51, WIDTH, 0.52, {
            fontSize: 18, color: C.muted, valign: 'top',
        });
        rectangle(page, LEFT, 6.96, WIDTH, 0.012, C.border);
        text(page, 'aiq-magnet-evals', LEFT, 7.08, WIDTH, 0.2, {
            fontSize: 11, color: C.muted,
        });
        return page;
    }

    function card(page, x, y, w, h, title, body, accent = C.blue, fill = C.white) {
        rectangle(page, x, y, w, h, fill, C.border);
        rectangle(page, x, y, 0.06, h, accent);
        text(page, title, x + 0.24, y + 0.24, w - 0.48, 0.71, {
            fontSize: 23, bold: true, color: accent, valign: 'top',
        });
        text(page, body, x + 0.24, y + 1.01, w - 0.48, h - 1.18, {
            fontSize: 19, valign: 'top',
        });
    }

    function band(page, value, y = 6.04) {
        rectangle(page, LEFT, y, WIDTH, 0.67, C.tealLight);
        text(page, value, LEFT + 0.2, y + 0.08, WIDTH - 0.4, 0.51, {
            fontSize: 17, bold: true, color: C.teal,
        });
    }

    function notes(page, body, ...sources) {
        page.addNotes([body, 'Sources in the repository:', ...sources.map(source => '- ' + source)].join('\n'));
    }

    function cover(title, subtitle) {
        const page = deck.addSlide();
        page.background = {color: C.dark};
        rectangle(page, 0, 0, 0.13, 7.5, C.cyan);
        text(page, title, LEFT, 1.12, WIDTH, 1.26, {
            fontSize: 53, bold: true, color: C.white,
        });
        text(page, subtitle, LEFT, 2.57, 10.86, 1.16, {
            fontSize: 27, color: C.light, valign: 'top',
        });
        return page;
    }

    function coverBand(page, value) {
        rectangle(page, LEFT, 4.63, WIDTH, 1.1, C.darkPanel);
        text(page, value, LEFT + 0.24, 4.78, WIDTH - 0.48, 0.8, {
            fontSize: 23, bold: true, color: C.cyan,
        });
    }

    async function write() {
        const output = path.join(__dirname, 'build', filename);
        fs.mkdirSync(path.dirname(output), {recursive: true});
        await deck.writeFile({fileName: output});
        console.log('Wrote ' + output);
    }

    return {text, rectangle, arrow, slide, card, band, notes, cover, coverBand, write};
}

module.exports = {makeDeck, C, MONO, REPO, LEFT, WIDTH};

import type { LearningCard } from "../types";


export function LearningCardView({ card }: { card: LearningCard }) {
  const example = card.examples[0];

  return (
    <div className="learning-card">
      <div className="card-heading">
        <span className="source-text">{card.source_text}</span>
        <h1>{card.title}</h1>
        <p>{card.translation}</p>
        <p>{card.pinyin}</p>
      </div>

      <table className="character-table">
        <thead>
          <tr>
            <th>Иероглиф</th>
            <th>Пиньинь</th>
            <th>Значение</th>
          </tr>
        </thead>
        <tbody>
          {card.characters.map((character, index) => (
            <tr key={`${character.hanzi}-${index}`}>
              <td>{character.hanzi}</td>
              <td>{character.pinyin}</td>
              <td>{character.meaning}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <p className="explanation">{card.explanation}</p>

      {example ? (
        <div className="example">
          <p>{example.hanzi}</p>
          <p>{example.pinyin}</p>
          <p>{example.translation}</p>
        </div>
      ) : null}
    </div>
  );
}

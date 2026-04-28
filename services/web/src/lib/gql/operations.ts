import { gql } from "urql";

export const AvailableTickersQuery = gql`
  query AvailableTickers {
    availableTickers
  }
`;

export const IntradayBarsQuery = gql`
  query IntradayBars($tickers: [String!], $frm: DateTime, $to: DateTime, $limit: Int!, $offset: Int!) {
    intradayBars(tickers: $tickers, frm: $frm, to: $to, limit: $limit, offset: $offset) {
      ticker
      ts
      open
      high
      low
      close
      adjClose
      volume
      ta
    }
  }
`;

export const IntradayBarStreamSubscription = gql`
  subscription IntradayBarStream($tickers: [String!]) {
    intradayBarStream(tickers: $tickers) {
      ticker
      ts
      open
      high
      low
      close
      adjClose
      volume
      ta
    }
  }
`;

export const TopReturnZscoreQuery = gql`
  query TopReturnZscore($limit: Int!) {
    topReturnZscore(limit: $limit) { ticker ts value absValue context updatedAt }
  }
`;
export const TopVolumeSpikeQuery = gql`
  query TopVolumeSpike($limit: Int!) {
    topVolumeSpike(limit: $limit) { ticker ts value absValue context updatedAt }
  }
`;
export const TopGapQuery = gql`
  query TopGap($limit: Int!) {
    topGap(limit: $limit) { ticker ts value absValue context updatedAt }
  }
`;

export const ScoreStreamSubscription = gql`
  subscription ScoreStream($tickers: [String!], $rules: [String!]) {
    scoreStream(tickers: $tickers, rules: $rules) {
      ticker rule ts value absValue context updatedAt
    }
  }
`;

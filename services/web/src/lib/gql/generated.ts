import { TypedDocumentNode as DocumentNode } from '@graphql-typed-document-node/core';
export type Maybe<T> = T | null;
export type InputMaybe<T> = Maybe<T>;
export type Exact<T extends { [key: string]: unknown }> = { [K in keyof T]: T[K] };
export type MakeOptional<T, K extends keyof T> = Omit<T, K> & { [SubKey in K]?: Maybe<T[SubKey]> };
export type MakeMaybe<T, K extends keyof T> = Omit<T, K> & { [SubKey in K]: Maybe<T[SubKey]> };
export type MakeEmpty<T extends { [key: string]: unknown }, K extends keyof T> = { [_ in K]?: never };
export type Incremental<T> = T | { [P in keyof T]?: P extends ' $fragmentName' | '__typename' ? T[P] : never };
/** All built-in and custom scalars, mapped to their actual values */
export type Scalars = {
  ID: { input: string; output: string; }
  String: { input: string; output: string; }
  Boolean: { input: boolean; output: boolean; }
  Int: { input: number; output: number; }
  Float: { input: number; output: number; }
  Date: { input: string; output: string; }
  DateTime: { input: string; output: string; }
  JSON: { input: Record<string, unknown> | unknown[] | null; output: Record<string, unknown> | unknown[] | null; }
};

export type Alert = {
  __typename?: 'Alert';
  context: Maybe<Scalars['JSON']['output']>;
  createdAt: Scalars['DateTime']['output'];
  rule: Scalars['String']['output'];
  severity: Scalars['String']['output'];
  threshold: Scalars['Float']['output'];
  ticker: Scalars['String']['output'];
  ts: Scalars['DateTime']['output'];
  value: Scalars['Float']['output'];
};

export type FredObservation = {
  __typename?: 'FredObservation';
  indicator: Scalars['String']['output'];
  ingestedAt: Maybe<Scalars['DateTime']['output']>;
  obsDate: Scalars['Date']['output'];
  value: Maybe<Scalars['Float']['output']>;
};

export type HistoricalBar = {
  __typename?: 'HistoricalBar';
  adjClose: Maybe<Scalars['Float']['output']>;
  close: Maybe<Scalars['Float']['output']>;
  high: Maybe<Scalars['Float']['output']>;
  low: Maybe<Scalars['Float']['output']>;
  open: Maybe<Scalars['Float']['output']>;
  ta: Scalars['JSON']['output'];
  taColumns: Scalars['JSON']['output'];
  ticker: Scalars['String']['output'];
  ts: Scalars['DateTime']['output'];
  volume: Maybe<Scalars['Float']['output']>;
};


export type HistoricalBarTaColumnsArgs = {
  names?: InputMaybe<Array<Scalars['String']['input']>>;
};

export type IntradayBar = {
  __typename?: 'IntradayBar';
  adjClose: Maybe<Scalars['Float']['output']>;
  close: Maybe<Scalars['Float']['output']>;
  high: Maybe<Scalars['Float']['output']>;
  low: Maybe<Scalars['Float']['output']>;
  open: Maybe<Scalars['Float']['output']>;
  ta: Scalars['JSON']['output'];
  taColumns: Scalars['JSON']['output'];
  ticker: Scalars['String']['output'];
  ts: Scalars['DateTime']['output'];
  volume: Maybe<Scalars['Float']['output']>;
};


export type IntradayBarTaColumnsArgs = {
  names?: InputMaybe<Array<Scalars['String']['input']>>;
};

export type LeaderboardRow = {
  __typename?: 'LeaderboardRow';
  absValue: Scalars['Float']['output'];
  context: Maybe<Scalars['JSON']['output']>;
  ticker: Scalars['String']['output'];
  ts: Scalars['DateTime']['output'];
  updatedAt: Scalars['DateTime']['output'];
  value: Scalars['Float']['output'];
};

export type ModelPredictionLogEntry = {
  __typename?: 'ModelPredictionLogEntry';
  horizon: Scalars['Int']['output'];
  loggedAt: Scalars['DateTime']['output'];
  modelId: Scalars['String']['output'];
  originTs: Scalars['DateTime']['output'];
  residual: Maybe<Scalars['Float']['output']>;
  stepIndex: Scalars['Int']['output'];
  targetTs: Scalars['DateTime']['output'];
  ticker: Scalars['String']['output'];
  yPred: Scalars['Float']['output'];
  yTrue: Maybe<Scalars['Float']['output']>;
};

export type Prediction = {
  __typename?: 'Prediction';
  horizon: Scalars['Int']['output'];
  modelId: Scalars['String']['output'];
  originTs: Scalars['DateTime']['output'];
  predictedAt: Scalars['DateTime']['output'];
  targetTs: Scalars['DateTime']['output'];
  ticker: Scalars['String']['output'];
  yPred: Scalars['Float']['output'];
  yTrue: Maybe<Scalars['Float']['output']>;
};

export type Query = {
  __typename?: 'Query';
  alerts: Array<Alert>;
  availableTickers: Array<Scalars['String']['output']>;
  fredObservations: Array<FredObservation>;
  historicalBars: Array<HistoricalBar>;
  intradayBars: Array<IntradayBar>;
  latestScores: Array<Score>;
  modelPredictionLog: Array<ModelPredictionLogEntry>;
  predictions: Array<Prediction>;
  topGap: Array<LeaderboardRow>;
  topReturnZscore: Array<LeaderboardRow>;
  topVolumeSpike: Array<LeaderboardRow>;
  trainedModel: Maybe<TrainedModel>;
  trainedModels: Array<TrainedModel>;
  trainingRuns: Array<TrainingRun>;
};


export type QueryAlertsArgs = {
  frm?: InputMaybe<Scalars['DateTime']['input']>;
  limit?: Scalars['Int']['input'];
  offset?: Scalars['Int']['input'];
  rules?: InputMaybe<Array<Scalars['String']['input']>>;
  severity?: InputMaybe<Scalars['String']['input']>;
  tickers?: InputMaybe<Array<Scalars['String']['input']>>;
  to?: InputMaybe<Scalars['DateTime']['input']>;
};


export type QueryFredObservationsArgs = {
  frm?: InputMaybe<Scalars['Date']['input']>;
  indicators?: InputMaybe<Array<Scalars['String']['input']>>;
  limit?: Scalars['Int']['input'];
  offset?: Scalars['Int']['input'];
  to?: InputMaybe<Scalars['Date']['input']>;
};


export type QueryHistoricalBarsArgs = {
  frm?: InputMaybe<Scalars['DateTime']['input']>;
  limit?: Scalars['Int']['input'];
  offset?: Scalars['Int']['input'];
  tickers?: InputMaybe<Array<Scalars['String']['input']>>;
  to?: InputMaybe<Scalars['DateTime']['input']>;
};


export type QueryIntradayBarsArgs = {
  frm?: InputMaybe<Scalars['DateTime']['input']>;
  limit?: Scalars['Int']['input'];
  offset?: Scalars['Int']['input'];
  tickers?: InputMaybe<Array<Scalars['String']['input']>>;
  to?: InputMaybe<Scalars['DateTime']['input']>;
};


export type QueryLatestScoresArgs = {
  limit?: Scalars['Int']['input'];
  offset?: Scalars['Int']['input'];
  orderBy?: Scalars['String']['input'];
  rule?: InputMaybe<Scalars['String']['input']>;
  tickers?: InputMaybe<Array<Scalars['String']['input']>>;
};


export type QueryModelPredictionLogArgs = {
  horizon?: InputMaybe<Scalars['Int']['input']>;
  limit?: Scalars['Int']['input'];
  modelId?: InputMaybe<Scalars['String']['input']>;
  offset?: Scalars['Int']['input'];
  ticker?: InputMaybe<Scalars['String']['input']>;
};


export type QueryPredictionsArgs = {
  frm?: InputMaybe<Scalars['DateTime']['input']>;
  limit?: Scalars['Int']['input'];
  modelId?: InputMaybe<Scalars['String']['input']>;
  offset?: Scalars['Int']['input'];
  ticker?: InputMaybe<Scalars['String']['input']>;
  to?: InputMaybe<Scalars['DateTime']['input']>;
};


export type QueryTopGapArgs = {
  limit?: Scalars['Int']['input'];
};


export type QueryTopReturnZscoreArgs = {
  limit?: Scalars['Int']['input'];
};


export type QueryTopVolumeSpikeArgs = {
  limit?: Scalars['Int']['input'];
};


export type QueryTrainedModelArgs = {
  modelId: Scalars['String']['input'];
};


export type QueryTrainedModelsArgs = {
  activeOnly?: Scalars['Boolean']['input'];
  family?: InputMaybe<Scalars['String']['input']>;
  horizon?: InputMaybe<Scalars['Int']['input']>;
  limit?: Scalars['Int']['input'];
  offset?: Scalars['Int']['input'];
  ticker?: InputMaybe<Scalars['String']['input']>;
  variant?: InputMaybe<Scalars['String']['input']>;
};


export type QueryTrainingRunsArgs = {
  frm?: InputMaybe<Scalars['DateTime']['input']>;
  limit?: Scalars['Int']['input'];
  offset?: Scalars['Int']['input'];
  status?: InputMaybe<Scalars['String']['input']>;
  to?: InputMaybe<Scalars['DateTime']['input']>;
};

export type Score = {
  __typename?: 'Score';
  absValue: Scalars['Float']['output'];
  context: Maybe<Scalars['JSON']['output']>;
  rule: Scalars['String']['output'];
  ticker: Scalars['String']['output'];
  ts: Scalars['DateTime']['output'];
  updatedAt: Scalars['DateTime']['output'];
  value: Scalars['Float']['output'];
};

export type Subscription = {
  __typename?: 'Subscription';
  alertStream: Alert;
  intradayBarStream: IntradayBar;
  scoreStream: Score;
};


export type SubscriptionAlertStreamArgs = {
  rules?: InputMaybe<Array<Scalars['String']['input']>>;
  severity?: InputMaybe<Scalars['String']['input']>;
  tickers?: InputMaybe<Array<Scalars['String']['input']>>;
};


export type SubscriptionIntradayBarStreamArgs = {
  tickers?: InputMaybe<Array<Scalars['String']['input']>>;
};


export type SubscriptionScoreStreamArgs = {
  rules?: InputMaybe<Array<Scalars['String']['input']>>;
  tickers?: InputMaybe<Array<Scalars['String']['input']>>;
};

export type TrainedModel = {
  __typename?: 'TrainedModel';
  artifactBackend: Scalars['String']['output'];
  artifactUri: Scalars['String']['output'];
  bestParams: Scalars['JSON']['output'];
  cvFolds: Scalars['Int']['output'];
  family: Scalars['String']['output'];
  featureSchemaHash: Scalars['String']['output'];
  holdoutEnd: Scalars['Date']['output'];
  holdoutStart: Scalars['Date']['output'];
  horizon: Scalars['Int']['output'];
  metrics: Scalars['JSON']['output'];
  modelId: Scalars['String']['output'];
  nTrials: Scalars['Int']['output'];
  optunaStorageUrl: Scalars['String']['output'];
  optunaStudyName: Scalars['String']['output'];
  priceColumn: Scalars['String']['output'];
  supersededAt: Maybe<Scalars['DateTime']['output']>;
  targetKind: Scalars['String']['output'];
  targetStrategy: Scalars['String']['output'];
  ticker: Scalars['String']['output'];
  trainEnd: Scalars['Date']['output'];
  trainStart: Scalars['Date']['output'];
  trainedAt: Scalars['DateTime']['output'];
  variant: Scalars['String']['output'];
};

export type TrainingRun = {
  __typename?: 'TrainingRun';
  configSnapshot: Scalars['JSON']['output'];
  error: Maybe<Scalars['String']['output']>;
  families: Array<Scalars['String']['output']>;
  finishedAt: Maybe<Scalars['DateTime']['output']>;
  horizons: Array<Scalars['Int']['output']>;
  nModelsTrained: Scalars['Int']['output'];
  runId: Scalars['String']['output'];
  startedAt: Scalars['DateTime']['output'];
  status: Scalars['String']['output'];
  tickers: Array<Scalars['String']['output']>;
};

export type AvailableTickersQueryVariables = Exact<{ [key: string]: never; }>;


export type AvailableTickersQuery = { __typename?: 'Query', availableTickers: Array<string> };

export type IntradayBarsQueryVariables = Exact<{
  tickers?: InputMaybe<Array<Scalars['String']['input']> | Scalars['String']['input']>;
  frm?: InputMaybe<Scalars['DateTime']['input']>;
  to?: InputMaybe<Scalars['DateTime']['input']>;
  limit: Scalars['Int']['input'];
  offset: Scalars['Int']['input'];
}>;


export type IntradayBarsQuery = { __typename?: 'Query', intradayBars: Array<{ __typename?: 'IntradayBar', ticker: string, ts: string, open: number | null, high: number | null, low: number | null, close: number | null, adjClose: number | null, volume: number | null, ta: Record<string, unknown> | unknown[] | null }> };

export type IntradayBarStreamSubscriptionVariables = Exact<{
  tickers?: InputMaybe<Array<Scalars['String']['input']> | Scalars['String']['input']>;
}>;


export type IntradayBarStreamSubscription = { __typename?: 'Subscription', intradayBarStream: { __typename?: 'IntradayBar', ticker: string, ts: string, open: number | null, high: number | null, low: number | null, close: number | null, adjClose: number | null, volume: number | null, ta: Record<string, unknown> | unknown[] | null } };

export type TopReturnZscoreQueryVariables = Exact<{
  limit: Scalars['Int']['input'];
}>;


export type TopReturnZscoreQuery = { __typename?: 'Query', topReturnZscore: Array<{ __typename?: 'LeaderboardRow', ticker: string, ts: string, value: number, absValue: number, context: Record<string, unknown> | unknown[] | null | null, updatedAt: string }> };

export type TopVolumeSpikeQueryVariables = Exact<{
  limit: Scalars['Int']['input'];
}>;


export type TopVolumeSpikeQuery = { __typename?: 'Query', topVolumeSpike: Array<{ __typename?: 'LeaderboardRow', ticker: string, ts: string, value: number, absValue: number, context: Record<string, unknown> | unknown[] | null | null, updatedAt: string }> };

export type TopGapQueryVariables = Exact<{
  limit: Scalars['Int']['input'];
}>;


export type TopGapQuery = { __typename?: 'Query', topGap: Array<{ __typename?: 'LeaderboardRow', ticker: string, ts: string, value: number, absValue: number, context: Record<string, unknown> | unknown[] | null | null, updatedAt: string }> };

export type ScoreStreamSubscriptionVariables = Exact<{
  tickers?: InputMaybe<Array<Scalars['String']['input']> | Scalars['String']['input']>;
  rules?: InputMaybe<Array<Scalars['String']['input']> | Scalars['String']['input']>;
}>;


export type ScoreStreamSubscription = { __typename?: 'Subscription', scoreStream: { __typename?: 'Score', ticker: string, rule: string, ts: string, value: number, absValue: number, context: Record<string, unknown> | unknown[] | null | null, updatedAt: string } };


export const AvailableTickersDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"query","name":{"kind":"Name","value":"AvailableTickers"},"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"availableTickers"}}]}}]} as unknown as DocumentNode<AvailableTickersQuery, AvailableTickersQueryVariables>;
export const IntradayBarsDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"query","name":{"kind":"Name","value":"IntradayBars"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"tickers"}},"type":{"kind":"ListType","type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"String"}}}}},{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"frm"}},"type":{"kind":"NamedType","name":{"kind":"Name","value":"DateTime"}}},{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"to"}},"type":{"kind":"NamedType","name":{"kind":"Name","value":"DateTime"}}},{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"limit"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"Int"}}}},{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"offset"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"Int"}}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"intradayBars"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"tickers"},"value":{"kind":"Variable","name":{"kind":"Name","value":"tickers"}}},{"kind":"Argument","name":{"kind":"Name","value":"frm"},"value":{"kind":"Variable","name":{"kind":"Name","value":"frm"}}},{"kind":"Argument","name":{"kind":"Name","value":"to"},"value":{"kind":"Variable","name":{"kind":"Name","value":"to"}}},{"kind":"Argument","name":{"kind":"Name","value":"limit"},"value":{"kind":"Variable","name":{"kind":"Name","value":"limit"}}},{"kind":"Argument","name":{"kind":"Name","value":"offset"},"value":{"kind":"Variable","name":{"kind":"Name","value":"offset"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"ticker"}},{"kind":"Field","name":{"kind":"Name","value":"ts"}},{"kind":"Field","name":{"kind":"Name","value":"open"}},{"kind":"Field","name":{"kind":"Name","value":"high"}},{"kind":"Field","name":{"kind":"Name","value":"low"}},{"kind":"Field","name":{"kind":"Name","value":"close"}},{"kind":"Field","name":{"kind":"Name","value":"adjClose"}},{"kind":"Field","name":{"kind":"Name","value":"volume"}},{"kind":"Field","name":{"kind":"Name","value":"ta"}}]}}]}}]} as unknown as DocumentNode<IntradayBarsQuery, IntradayBarsQueryVariables>;
export const IntradayBarStreamDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"subscription","name":{"kind":"Name","value":"IntradayBarStream"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"tickers"}},"type":{"kind":"ListType","type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"String"}}}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"intradayBarStream"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"tickers"},"value":{"kind":"Variable","name":{"kind":"Name","value":"tickers"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"ticker"}},{"kind":"Field","name":{"kind":"Name","value":"ts"}},{"kind":"Field","name":{"kind":"Name","value":"open"}},{"kind":"Field","name":{"kind":"Name","value":"high"}},{"kind":"Field","name":{"kind":"Name","value":"low"}},{"kind":"Field","name":{"kind":"Name","value":"close"}},{"kind":"Field","name":{"kind":"Name","value":"adjClose"}},{"kind":"Field","name":{"kind":"Name","value":"volume"}},{"kind":"Field","name":{"kind":"Name","value":"ta"}}]}}]}}]} as unknown as DocumentNode<IntradayBarStreamSubscription, IntradayBarStreamSubscriptionVariables>;
export const TopReturnZscoreDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"query","name":{"kind":"Name","value":"TopReturnZscore"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"limit"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"Int"}}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"topReturnZscore"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"limit"},"value":{"kind":"Variable","name":{"kind":"Name","value":"limit"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"ticker"}},{"kind":"Field","name":{"kind":"Name","value":"ts"}},{"kind":"Field","name":{"kind":"Name","value":"value"}},{"kind":"Field","name":{"kind":"Name","value":"absValue"}},{"kind":"Field","name":{"kind":"Name","value":"context"}},{"kind":"Field","name":{"kind":"Name","value":"updatedAt"}}]}}]}}]} as unknown as DocumentNode<TopReturnZscoreQuery, TopReturnZscoreQueryVariables>;
export const TopVolumeSpikeDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"query","name":{"kind":"Name","value":"TopVolumeSpike"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"limit"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"Int"}}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"topVolumeSpike"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"limit"},"value":{"kind":"Variable","name":{"kind":"Name","value":"limit"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"ticker"}},{"kind":"Field","name":{"kind":"Name","value":"ts"}},{"kind":"Field","name":{"kind":"Name","value":"value"}},{"kind":"Field","name":{"kind":"Name","value":"absValue"}},{"kind":"Field","name":{"kind":"Name","value":"context"}},{"kind":"Field","name":{"kind":"Name","value":"updatedAt"}}]}}]}}]} as unknown as DocumentNode<TopVolumeSpikeQuery, TopVolumeSpikeQueryVariables>;
export const TopGapDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"query","name":{"kind":"Name","value":"TopGap"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"limit"}},"type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"Int"}}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"topGap"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"limit"},"value":{"kind":"Variable","name":{"kind":"Name","value":"limit"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"ticker"}},{"kind":"Field","name":{"kind":"Name","value":"ts"}},{"kind":"Field","name":{"kind":"Name","value":"value"}},{"kind":"Field","name":{"kind":"Name","value":"absValue"}},{"kind":"Field","name":{"kind":"Name","value":"context"}},{"kind":"Field","name":{"kind":"Name","value":"updatedAt"}}]}}]}}]} as unknown as DocumentNode<TopGapQuery, TopGapQueryVariables>;
export const ScoreStreamDocument = {"kind":"Document","definitions":[{"kind":"OperationDefinition","operation":"subscription","name":{"kind":"Name","value":"ScoreStream"},"variableDefinitions":[{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"tickers"}},"type":{"kind":"ListType","type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"String"}}}}},{"kind":"VariableDefinition","variable":{"kind":"Variable","name":{"kind":"Name","value":"rules"}},"type":{"kind":"ListType","type":{"kind":"NonNullType","type":{"kind":"NamedType","name":{"kind":"Name","value":"String"}}}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"scoreStream"},"arguments":[{"kind":"Argument","name":{"kind":"Name","value":"tickers"},"value":{"kind":"Variable","name":{"kind":"Name","value":"tickers"}}},{"kind":"Argument","name":{"kind":"Name","value":"rules"},"value":{"kind":"Variable","name":{"kind":"Name","value":"rules"}}}],"selectionSet":{"kind":"SelectionSet","selections":[{"kind":"Field","name":{"kind":"Name","value":"ticker"}},{"kind":"Field","name":{"kind":"Name","value":"rule"}},{"kind":"Field","name":{"kind":"Name","value":"ts"}},{"kind":"Field","name":{"kind":"Name","value":"value"}},{"kind":"Field","name":{"kind":"Name","value":"absValue"}},{"kind":"Field","name":{"kind":"Name","value":"context"}},{"kind":"Field","name":{"kind":"Name","value":"updatedAt"}}]}}]}}]} as unknown as DocumentNode<ScoreStreamSubscription, ScoreStreamSubscriptionVariables>;
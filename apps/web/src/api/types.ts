import type { components } from "./schema";

type S = components["schemas"];

export type MaterialInput = S["MaterialInput"];
export type MaterialModelRequest = S["MaterialModelRequest"];
export type MaterialModelResponse = S["MaterialModelResponse"];
export type TensionRequest = S["TensionRequest"];
export type TensionResponse = S["TensionResponse"];
export type TensionInput = S["TensionInput"];
export type GradeOut = S["GradeOut"];
export type SymbolOut = S["SymbolOut"];
export type InputHelpOut = S["InputHelpOut"];
export type CoefficientsOut = S["CoefficientsOut"];
export type TraceStepOut = S["TraceStepOut"];
export type SourceOut = S["SourceOut"];
export type SourceKind = S["SourceKind"];
export type GraphView = S["GraphView"];
export type StainlessFamily = S["StainlessFamily"];
export type SectionType = S["SectionType"];

export type DeformationRequest = S["DeformationRequest"];
export type DeformationResponse = S["DeformationResponse"];
export type GeometryInput = S["GeometryInput"];
export type GeometryKindKey = S["GeometryKindKey"];
export type SigmaCrMethodKey = S["SigmaCrMethodKey"];
export type StripCaseKey = S["StripCaseKey"];
export type SignatureOut = S["SignatureOut"];
export type PlateInput = S["PlateInput"];
export type FamilyKey = S["FamilyKey"];
export type PlateOut = S["PlateOut"];
export type StrainLimitOut = S["StrainLimitOut"];

export type CompressionRequest = S["CompressionRequest"];
export type CompressionResponse = S["CompressionResponse"];

export type BendingRequest = S["BendingRequest"];
export type BendingResponse = S["BendingResponse"];
export type BendingParameterRowOut = S["BendingParameterRowOut"];
export type BendingAxisKey = S["BendingAxisKey"];

export type ComparisonRequest = S["ComparisonRequest"];
export type ComparisonResponse = S["ComparisonResponse"];
export type ComparisonPointOut = S["ComparisonPointOut"];
export type ReferenceSectionOut = S["ReferenceSectionOut"];

export type SectionPropertiesRequest = S["SectionPropertiesRequest"];
export type CustomPropertiesRequest = S["CustomPropertiesRequest"];
export type SectionPropertiesResponse = S["SectionPropertiesResponse"];
export type PropertyRowOut = S["PropertyRowOut"];

export type StageFramesOut = S["StageFramesOut"];
export type StageFrameOut = S["StageFrameOut"];
export type ResultantsOut = S["ResultantsOut"];
export type ForcePartOut = S["ForcePartOut"];
export type LoadCaseKey = S["LoadCaseKey"];
export type FrameMarkKey = S["FrameMarkKey"];
export type ModelValuesOut = S["ModelValuesOut"];

export type CombinedRequest = S["CombinedRequest"];
export type CombinedResponse = S["CombinedResponse"];
export type CombinedCase = S["CombinedCase"];
export type CombinedAxisRequest = S["CombinedAxisRequest"];
export type SummaryRequest = S["SummaryRequest"];
export type SummaryResponse = S["SummaryResponse"];
export type SummaryCaseOut = S["SummaryCaseOut"];
export type CompressionCase = S["CompressionCase"];
export type BendingCase = S["BendingCase"];
export type MemberTypeKey = S["MemberTypeKey"];
export type MemberTypeOut = S["MemberTypeOut"];
export type ColdFormedInput = S["ColdFormedInput"];
export type ColdFormedProductKey = S["ColdFormedProductKey"];
export type NeutralAxisRequest = S["NeutralAxisRequest"];
export type DesignAxisMethodKey = S["DesignAxisMethodKey"];
export type DecisionStepOut = S["DecisionStepOut"];
export type DetectedSectionOut = S["DetectedSectionOut"];

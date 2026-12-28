import type { Language } from "@/types/solver";

export interface UiStrings {
  inputLabel: string;
  inputPlaceholder: string;
  examplesLabel: string;
  solveButton: string;
  solvingButton: string;
  clearButton: string;
  copyLatexLabel: string;
  copiedLabel: string;
  pasteLatexLabel: string;
  pastedLabel: string;
  pasteFallbackPlaceholder: string;
  pasteApplyLabel: string;
  scanMathLabel: string;
  scanReadyNotice: string;
  formulasButton: string;
  formulasTitle: string;
  formulaGradeAll: string;
  formulaGradeAllShort: string;
  formulaGradePrefix: string;
  formulaGradeSelectLabel: string;
  formulaSearchPlaceholder: string;
  formulaAllTab: string;
  formulaPinnedTab: string;
  formulaRecentLabel: string;
  formulaInsert: string;
  formulaInsertedToast: string;
  formulaTryExample: string;
  formulaPinLabel: string;
  formulaUnpinLabel: string;
  formulaEmptyTitle: string;
  formulaEmptyReset: string;
  formulaUnitCircleTitle: string;
  formulaSpecialAnglesTitle: string;
  formulaCloseLabel: string;
  sympyVerified: string;
  formalSolutionHeading: string;
  tapStepHint: string;
  whyThisStep: string;
  finalAnswerHeading: string;
  editProblemButton: string;
  moreActionsLabel: string;
  unsupportedTitle: string;
  currentlySupportedHeading: string;
  trySupportedExample: string;
  emptyInputError: string;
  networkError: string;
  tabs: {
    numbers: string;
    functions: string;
    calculus: string;
  };
  // Header mode toggle & utility menu
  modeSolve: string;
  modeFunctionStudy: string;
  modeVectors: string;
  modeConics: string;
  modeComplex: string;
  complexInputPlaceholder: string;
  complexScanHeading: string;
  complexScanReadingStatus: string;
  complexScanSuccessBanner: string;
  complexScanReviewNoteFallback: string;
  complexEmptyInputError: string;
  complexNoQuestionsError: string;
  complexInvalidExponentError: string;
  complexInvalidDegreeError: string;
  complexMaxPowersError: string;
  complexPickerTitle: string;
  complexPowerExponentLabel: string;
  complexPowerTargetLabel: string;
  complexRootDegreeLabel: string;
  complexAddParamConfirmButton: string;
  complexExplainToggle: string;
  complexHideExplainToggle: string;
  complexQuestionTitles: {
    algebraic_form: string;
    conjugate: string;
    reciprocal: string;
    real_imag: string;
    modulus_arg: string;
    trig_form: string;
    exp_form: string;
    power: string;
    nth_roots: string;
    solve_equation: string;
    chained_eval: string;
  };
  conicTypeLabels: {
    parabola: string;
    ellipse: string;
    hyperbola: string;
  };
  conicScanHeading: string;
  conicScanReadingStatus: string;
  conicScanSuccessBanner: string;
  conicEquationPlaceholder: string;
  conicEmptyEquationError: string;
  conicNoQuestionsError: string;
  conicBackButton: string;
  conicConditionsHeading: string;
  conicSwitchToEquationButton: string;
  conicAllQuestionsAdded: string;
  conicModeAnalyze: string;
  conicModeConstruct: string;
  conicTangentAtPoint: string;
  conicTangentFromPoint: string;
  conicTangentParallel: string;
  conicTangentPerp: string;
  conicTangentPointLabel: string;
  conicTangentLineLabel: string;
  conicTangentMissingError: string;
  conicConstructPresetLabel: string;
  conicConstructAxisLabel: string;
  conicAxisHorizontal: string;
  conicAxisVertical: string;
  conicConstructMissingError: string;
  conicConstructUseIntercepts: string;
  conicConstructUseSemiAxes: string;
  conicConstructPresets: {
    parabola: {
      focus_directrix: string;
      vertex_focus: string;
      vertex_point: string;
    };
    ellipse: {
      foci_sum: string;
      foci_vertices: string;
      center_axes: string;
      center_focus_point: string;
    };
    hyperbola: {
      foci_diff: string;
      foci_vertices: string;
      vertices_asymptotes: string;
      foci_asymptotes: string;
      center_vertex_focus: string;
    };
  };
  conicQuestionTitles: {
    parabola: {
      standard_equation: string;
      elements: string;
      directrix_or_asymptotes: string;
      axis_intersections: string;
      eccentricity: string;
      tangent: string;
      unknown_points: string;
      graph: string;
    };
    ellipse: {
      standard_equation: string;
      elements: string;
      directrix_or_asymptotes: string;
      axis_intersections: string;
      eccentricity: string;
      tangent: string;
      unknown_points: string;
      graph: string;
    };
    hyperbola: {
      standard_equation: string;
      elements: string;
      directrix_or_asymptotes: string;
      axis_intersections: string;
      eccentricity: string;
      tangent: string;
      unknown_points: string;
      graph: string;
    };
  };
  menuButtonLabel: string;
  menuLanguageLabel: string;
  menuThemeLabel: string;
  // Grade 12 3D/2D Vector Workspace (វ៉ិចទ័រ)
  vecManualTab: string;
  vecScanTab: string;
  vecScanHeading: string;
  vecScanReadingStatus: string;
  vecScanSuccessBanner: string;
  vecScanUnsupportedHeading: string;
  vecScanNotesPrefix: string;
  vecScanWarningFallback: string;
  vecScanDismissLabel: string;
  vecClearButton: string;
  vecClearedToast: string;
  vecUndoButton: string;
  vecPointsHeading: string;
  vecAddPointButton: string;
  vecRemovePointLabel: string;
  vecQuestionsHeading: string;
  vecAddQuestionButton: string;
  vecEmptyQuestionsHint: string;
  vecRemoveQuestionLabel: string;
  vecSheetTitleAdd: string;
  vecSheetTitleEdit: string;
  vecSheetSaveButton: string;
  vecSheetAddConfirmButton: string;
  vecSheetCancelButton: string;
  vecCatBasic: string;
  vecCatProducts: string;
  vecCatGeometry: string;
  vecCatSpace: string;
  vecAddPairButton: string;
  vecAddTermButton: string;
  vecAtVertexLabel: string;
  vecVectorLabel: string;
  vecVector1Label: string;
  vecVector2Label: string;
  vecPointsLabel: string;
  vecPointLabel: string;
  vecNormalVectorLabel: string;
  vecDirectionVectorLabel: string;
  vecPlaneCoeffsLabel: string;
  vecCenterLabel: string;
  vecRadiusLabel: string;
  vecSurfacePointLabel: string;
  vecDiameterLabel: string;
  vecPlaneMode3Pts: string;
  vecPlaneModePointNormal: string;
  vecPlaneModePointPerpVec: string;
  vecLineMode2Pts: string;
  vecLineModePointDir: string;
  vecLineModePointVec: string;
  vecDistModeCoeffs: string;
  vecDistMode3Pts: string;
  vecSphereModeCenterRadius: string;
  vecSphereModeCenterPoint: string;
  vecSphereModeDiameter: string;
  vecTriEquilateral: string;
  vecTriIsosceles: string;
  vecTriRightIsosceles: string;
  vecShapeAuto: string;
  vecQuadParallelogram: string;
  vecQuadRectangle: string;
  vecQuadRhombus: string;
  vecQuadSquare: string;
  vecCoeffPlaceholder: string;
  vecEmptyResultTitle: string;
  vecNoOpsError: string;
  vecInvalidCoordError: string;
  vec3dOnlyHint: string;
  vecOpLabels: {
    point_vector: string;
    magnitude: string;
    dot: string;
    orthogonal: string;
    right_triangle: string;
    angle: string;
    cross: string;
    collinear: string;
    triangle_area: string;
    parallelogram_area: string;
    linear_combination: string;
    midpoint: string;
    parallelogram_vertex: string;
    plane_equation: string;
    line_equation: string;
    point_to_plane_distance: string;
    sphere_equation: string;
    triangle_type: string;
    coplanar: string;
    tetrahedron_volume: string;
    quadrilateral_type: string;
    unit_vector: string;
    scalar_triple_product: string;
    parallelepiped_volume: string;
    plane_relation: string;
    point_to_line_distance: string;
    parallel_planes_distance: string;
    line_plane_intersection: string;
  };
  // Function Study (Batch 6B)
  fsManualTab: string;
  fsScanTab: string;
  fsScanHeading: string;
  fsScanPrimaryButton: string;
  fsScanTakePhotoButton: string;
  fsScanUploadPhotoButton: string;
  fsScanReadingStatus: string;
  fsScanRetakeButton: string;
  fsScanRetryButton: string;
  fsScanPrepareError: string;
  fsScanLowConfidenceNotice: string;
  fsScanWarningFallback: string;
  fsScanPendingNotice: string;
  fsSwitchToManualButton: string;
  fsPrimaryFnTitle: string;
  fsPrimaryFnPlaceholder: string;
  fsAuxFnTitle: string;
  fsAuxFnAddButton: string;
  fsAuxFnRemoveButton: string;
  fsAuxFnPlaceholder: string;
  fsDomainOptionalLabel: string;
  fsDomainPlaceholder: string;
  fsPreviewLabel: string;
  fsHintsTitle: string;
  fsHintsAddButton: string;
  fsHintsEmpty: string;
  fsHintKindLabel: string;
  fsHintPositiveExpr: string;
  fsHintLimitGiven: string;
  fsHintApproxValue: string;
  fsHintRawNote: string;
  fsHintExprPlaceholder: string;
  fsHintTargetPlaceholder: string;
  fsHintValuePlaceholder: string;
  fsHintNotePlaceholder: string;
  fsCoreTasksLabel: string;
  fsAddPartButton: string;
  fsPreSolveTitle: string;
  fsEditButton: string;
  fsDoneButton: string;
  fsQuickDomainAria: string;
  fsSolveButton: string;
  fsSolvingButton: string;
  fsActivePartsUnit: string;
  fsActiveHintsUnit: string;
  fsNoTasksSelected: string;
  fsEmptyFunctionError: string;
  fsSolutionHeading: string;
  fsThereforeLabel: string;
  fsUnsupportedTaskNotice: string;
  fsNeedsManualNotice: string;
  fsVariationTableTitle: string;
  fsExtremaLabel: string;
  fsGraphTitle: string;
  fsGraphAsymptotesLayer: string;
  fsGraphTangentsLayer: string;
  fsGraphPointsLayer: string;
  fsTracePointLabel: string;
  fsTracePointOff: string;
  fsContinuationShort: string;
  fsApproxNotePrefix: string;
  fsEmptyResultTitle: string;
  fsTaskLabels: {
    domain: string;
    limits: string;
    asymptotes: string;
    derivative_verify: string;
    variation_table: string;
    rewrite_verify: string;
    relative_position: string;
    tangent_line: string;
    ivt_root: string;
    evaluate_points: string;
    parity: string;
    sign_study: string;
    auxiliary_derivative: string;
    area: string;
    symmetry: string;
    inflection_point: string;
    tangent_condition: string;
    root_discussion: string;
  };
  fsRootTableParamCol: string;
  fsRootTableCountCol: string;
  fsParamRootParam: string;
  fsSheetTitle: string;
  fsSheetPartType: string;
  fsSheetTargetFn: string;
  fsSheetLabelField: string;
  fsSheetAddConfirm: string;
  fsSheetCancel: string;
  fsParamTargetExpr: string;
  fsParamLineEq: string;
  fsParamRefCurveOptional: string;
  fsParamCompareMode: string;
  fsParamCompareLine: string;
  fsParamCompareFn: string;
  fsParamTangentMode: string;
  fsParamTangentAtX: string;
  fsParamTangentParallel: string;
  fsParamTanCondRelation: string;
  fsParamTanCondSlope: string;
  fsParamTanCondParallel: string;
  fsParamTanCondPerp: string;
  fsParamTanCondSlopeInput: string;
  fsParamTanCondLineInput: string;
  fsParamSymMode: string;
  fsParamSymCenter: string;
  fsParamSymAxis: string;
  fsParamSymA: string;
  fsParamSymB: string;
  fsParamAbscissa: string;
  fsParamSlope: string;
  fsParamIntervalA: string;
  fsParamIntervalB: string;
  fsParamRequireUnique: string;
  fsParamPointsList: string;
  fsParamDerivMode: string;
  fsParamDerivCompute: string;
  fsParamDerivMatchExpr: string;
  fsParamDerivMatchAux: string;
  fsParamAsymptoteSide: string;
  fsParamSideBoth: string;
  fsParamAuxName: string;
  fsParamAuxExpr: string;
  fsParamAreaLineOptional: string;
  fsParamValidationMissing: string;
}

export const UI_STRINGS: Record<Language, UiStrings> = {
  km: {
    inputLabel: "បញ្ចូលលំហាត់គណិតវិទ្យា",
    inputPlaceholder: "វាយបញ្ចូល",
    examplesLabel: "សាកល្បងលំហាត់គំរូ",
    solveButton: "ដោះស្រាយលំហាត់",
    solvingButton: "កំពុងដោះស្រាយ...",
    clearButton: "លុប",
    copyLatexLabel: "ចម្លង",
    copiedLabel: "បានចម្លង",
    pasteLatexLabel: "បិទភ្ជាប់",
    pastedLabel: "បានបិទភ្ជាប់",
    pasteFallbackPlaceholder: "បិទភ្ជាប់នៅទីនេះ...",
    pasteApplyLabel: "បញ្ចូល",
    scanMathLabel: "ស្កេនលំហាត់",
    scanReadyNotice: "ស្កេនរួចរាល់ — សូមពិនិត្យរូបមន្តមុនចុចដោះស្រាយ",
    formulasButton: "រូបមន្ត",
    formulasTitle: "រូបមន្តថ្នាក់ទី ៧–១២",
    formulaGradeAll: "ទាំងអស់ (ទី ៧–១២)",
    formulaGradeAllShort: "ទាំងអស់",
    formulaGradePrefix: "ថ្នាក់ទី ",
    formulaGradeSelectLabel: "ជ្រើសរើសថ្នាក់",
    formulaSearchPlaceholder: "ស្វែងរករូបមន្ត ឬជំពូក...",
    formulaAllTab: "ទាំងអស់",
    formulaPinnedTab: "រក្សាទុក",
    formulaRecentLabel: "ថ្មីៗ",
    formulaInsert: "បញ្ចូល",
    formulaInsertedToast: "បានបញ្ចូលទៅប្រអប់គណនា",
    formulaTryExample: "សាកល្បង",
    formulaPinLabel: "រក្សាទុករូបមន្ត",
    formulaUnpinLabel: "ដកចេញពីរក្សាទុក",
    formulaEmptyTitle: "រកមិនឃើញរូបមន្តត្រូវនឹងការស្វែងរកទេ",
    formulaEmptyReset: "បង្ហាញទាំងអស់វិញ",
    formulaUnitCircleTitle: "រង្វង់ត្រីកោណមាត្រ",
    formulaSpecialAnglesTitle: "តារាងមុំពិសេស",
    formulaCloseLabel: "បិទ",
    sympyVerified: "ផ្ទៀងផ្ទាត់ SymPy",
    formalSolutionHeading: "ដំណោះស្រាយផ្លូវការ",
    tapStepHint: "ចុចលើជំហានណាមួយ ដើម្បីមើលការពន្យល់",
    whyThisStep: "ហេតុអ្វីជំហាននេះត្រឹមត្រូវ?",
    finalAnswerHeading: "ចម្លើយចុងក្រោយ",
    editProblemButton: "កែលំហាត់ឡើងវិញ",
    moreActionsLabel: "ផ្សេងទៀត",
    unsupportedTitle: "មិនទាន់គាំទ្រប្រភេទលំហាត់នេះទេ",
    currentlySupportedHeading: "ប្រភេទលំហាត់ដែលគាំទ្របច្ចុប្បន្ន",
    trySupportedExample: "សាកល្បងលំហាត់លីមីត",
    emptyInputError: "សូមបញ្ចូលលំហាត់គណិតវិទ្យាជាមុនសិន។",
    networkError:
      "មិនអាចភ្ជាប់ទៅម៉ាស៊ីនមេបានទេ។ សូមពិនិត្យថា FastAPI កំពុងដំណើរការលើ port 8000។",
    tabs: {
      numbers: "123",
      functions: "f(x)",
      calculus: "lim / ∫",
    },
    modeSolve: "គណនា",
    modeFunctionStudy: "សិក្សាអនុគមន៍",
    modeVectors: "វ៉ិចទ័រ",
    modeConics: "កោនិក",
    modeComplex: "ចំនួនកុំផ្លិច",
    complexInputPlaceholder: "វាយបញ្ចូល",
    complexScanHeading: "ស្កេនលំហាត់ចំនួនកុំផ្លិច",
    complexScanReadingStatus: "កំពុងអានលំហាត់ចំនួនកុំផ្លិច...",
    complexScanSuccessBanner:
      "បានស្កេនរួចរាល់ — សូមពិនិត្យសញ្ញា (+) / (-) និងទិន្នន័យមុនពេលដោះស្រាយ",
    complexScanReviewNoteFallback:
      "សូមពិនិត្យនិទស្សន្ត និងសញ្ញាកុំផ្លិចឆ្លាស់ឡើងវិញមុនចុចដោះស្រាយ។",
    complexEmptyInputError: "សូមវាយបញ្ចូលកន្សោម ឬសមីការចំនួនកុំផ្លិចជាមុនសិន។",
    complexNoQuestionsError: "សូមរក្សាយ៉ាងតិច ១ សំណួរ មុនចុចដោះស្រាយ។",
    complexInvalidExponentError: "និទស្សន្ត n ត្រូវជាចំនួនគត់ (ពី -100000 ដល់ 100000)។",
    complexInvalidDegreeError: "ដឺក្រេឫស n ត្រូវជាចំនួនគត់ពី 2 ដល់ 12 ។",
    complexMaxPowersError: "អាចបន្ថែមសំណួរស្វ័យគុណបានច្រើនបំផុត ៨ ក្នុងមួយដង។",
    complexPickerTitle: "ជ្រើសរើសសំណួរចំនួនកុំផ្លិច",
    complexPowerExponentLabel: "និទស្សន្ត n",
    complexPowerTargetLabel: "អថេរគោលដៅ",
    complexRootDegreeLabel: "ដឺក្រេឫស n",
    complexAddParamConfirmButton: "បន្ថែម",
    complexExplainToggle: "ពន្យល់",
    complexHideExplainToggle: "លាក់ការពន្យល់",
    complexQuestionTitles: {
      algebraic_form: "សរសេរជាទម្រង់ពិជគណិត a + bi",
      conjugate: "រកចំនួនកុំផ្លិចឆ្លាស់",
      reciprocal: "រកចំនួនច្រាស 1/z",
      real_imag: "ផ្នែកពិត និងផ្នែកនិម្មិត",
      modulus_arg: "ម៉ូឌុល និងអាគុយម៉ង់",
      trig_form: "ទម្រង់ត្រីកោណមាត្រ",
      exp_form: "ទម្រង់អ៊ិចស្ប៉ូណង់ស្យែល",
      power: "ស្វ័យគុណ (ដឺម័រ)",
      nth_roots: "រកឫសទី n",
      solve_equation: "ដោះស្រាយសមីការក្នុង ℂ",
      chained_eval: "គណនាអថេរតៗគ្នា",
    },
    conicTypeLabels: {
      parabola: "ប៉ារ៉ាបូល",
      ellipse: "អេលីប",
      hyperbola: "អ៊ីពែបូល",
    },
    conicScanHeading: "ស្កេនលំហាត់កោនិក",
    conicScanReadingStatus: "កំពុងអានលំហាត់កោនិក...",
    conicScanSuccessBanner:
      "បានស្កេនរួចរាល់ — សូមពិនិត្យសញ្ញា (+) / (-) និងទិន្នន័យមុនពេលដោះស្រាយ",
    conicEquationPlaceholder: "វាយបញ្ចូលសមីការ",
    conicEmptyEquationError: "សូមបញ្ចូលសមីការកោនិកជាមុនសិន។",
    conicNoQuestionsError: "សូមរក្សាយ៉ាងតិច ១ សំណួរ មុនចុចដោះស្រាយ។",
    conicBackButton: "ត្រឡប់ក្រោយ",
    conicConditionsHeading: "ទិន្នន័យដែលបានស្កេន",
    conicSwitchToEquationButton: "បញ្ចូលសមីការវិញ",
    conicAllQuestionsAdded: "បានបន្ថែមសំណួរទាំងអស់ហើយ",
    conicModeAnalyze: "សិក្សាសមីការ",
    conicModeConstruct: "រកសមីការ",
    conicTangentAtPoint: "ប៉ះត្រង់",
    conicTangentFromPoint: "កាត់តាម",
    conicTangentParallel: "ស្រប",
    conicTangentPerp: "កែង",
    conicTangentPointLabel: "ចំណុច M(x₀, y₀)",
    conicTangentLineLabel: "បន្ទាត់ ax + by + c = 0",
    conicTangentMissingError: "សូមបំពេញទិន្នន័យលក្ខខណ្ឌបន្ទាត់ប៉ះជាមុនសិន។",
    conicConstructPresetLabel: "លក្ខខណ្ឌដែលគេឱ្យ",
    conicConstructAxisLabel: "ទិសអ័ក្សឆ្លុះ",
    conicAxisHorizontal: "ដេក (Ox)",
    conicAxisVertical: "ឈរ (Oy)",
    conicConstructMissingError: "សូមបំពេញទិន្នន័យលក្ខខណ្ឌទាំងអស់ជាមុនសិន។",
    conicConstructUseIntercepts: "ចំណុចកាត់អ័ក្ស",
    conicConstructUseSemiAxes: "កន្លះអ័ក្ស a, b",
    conicConstructPresets: {
      parabola: {
        focus_directrix: "កំណុំ F + បន្ទាត់ប្រាប់ទិស D",
        vertex_focus: "កំពូល S + កំណុំ F",
        vertex_point: "កំពូល S + ចំណុច A + ទិសអ័ក្ស",
      },
      ellipse: {
        foci_sum: "កំណុំ F₁, F₂ + ផលបូកចម្ងាយ 2a",
        foci_vertices: "កំណុំ F₁, F₂ + កំពូល V₁, V₂",
        center_axes: "ផ្ចិត I + កន្លះអ័ក្ស / ចំណុចកាត់អ័ក្ស",
        center_focus_point: "ផ្ចិត I + កំណុំ F + ចំណុច P",
      },
      hyperbola: {
        foci_diff: "កំណុំ F₁, F₂ + ផលដកចម្ងាយ 2a",
        foci_vertices: "កំណុំ F₁, F₂ + កំពូល V₁, V₂",
        vertices_asymptotes: "កំពូល V₁, V₂ + អាស៊ីមតូត",
        foci_asymptotes: "កំណុំ F₁, F₂ + អាស៊ីមតូត",
        center_vertex_focus: "ផ្ចិត I + កំពូល V + កំណុំ F",
      },
    },
    conicQuestionTitles: {
      parabola: {
        standard_equation: "បំប្លែងទៅជាសមីការស្តង់ដារ",
        elements: "កំពូល កំណុំ និងអ័ក្សឆ្លុះ",
        directrix_or_asymptotes: "បន្ទាត់ដេរិកទ្រីស",
        axis_intersections: "ចំណុចប្រសព្វអ័ក្ស",
        eccentricity: "អិចសង់ទ្រីស៊ីតេ",
        tangent: "បន្ទាត់ប៉ះ",
        unknown_points: "រកកូអរដោនេចំណុចលើកោនិក",
        graph: "ក្រាហ្វប៉ារ៉ាបូល",
      },
      ellipse: {
        standard_equation: "បំប្លែងទៅជាសមីការស្តង់ដារ",
        elements: "ផ្ចិត កំពូល និងកំណុំ",
        directrix_or_asymptotes: "បន្ទាត់ដេរិកទ្រីស",
        axis_intersections: "ចំណុចប្រសព្វអ័ក្ស",
        eccentricity: "អិចសង់ទ្រីស៊ីតេ",
        tangent: "បន្ទាត់ប៉ះ",
        unknown_points: "រកកូអរដោនេចំណុចលើកោនិក",
        graph: "ក្រាហ្វអេលីប",
      },
      hyperbola: {
        standard_equation: "បំប្លែងទៅជាសមីការស្តង់ដារ",
        elements: "ផ្ចិត កំពូល និងកំណុំ",
        directrix_or_asymptotes: "សមីការអាស៊ីមតូត",
        axis_intersections: "ចំណុចប្រសព្វអ័ក្ស",
        eccentricity: "អិចសង់ទ្រីស៊ីតេ",
        tangent: "បន្ទាត់ប៉ះ",
        unknown_points: "រកកូអរដោនេចំណុចលើកោនិក",
        graph: "ក្រាហ្វអ៊ីពែបូល",
      },
    },
    menuButtonLabel: "ម៉ឺនុយ",
    menuLanguageLabel: "ភាសា",
    menuThemeLabel: "រូបរាង",
    vecManualTab: "វាយបញ្ចូលផ្ទាល់",
    vecScanTab: "ស្កេនលំហាត់",
    vecScanHeading: "ស្កេនលំហាត់វ៉ិចទ័រ",
    vecScanReadingStatus: "កំពុងអានលំហាត់វ៉ិចទ័រ...",
    vecScanSuccessBanner:
      "បានស្កេនរួចរាល់ — សូមពិនិត្យសញ្ញា (+) / (-) នៃចំណុចមុនពេលដោះស្រាយ",
    vecScanUnsupportedHeading: "សំណួររងដែលមិនទាន់គាំទ្រដោយស្វ័យប្រវត្តិ",
    vecScanNotesPrefix: "កំណត់ចំណាំ",
    vecScanWarningFallback:
      "ផ្នែកមិនមែនវ៉ិចទ័រខ្លះត្រូវបានរំលង ឬត្រូវការពិនិត្យសញ្ញា (+) / (-) ឡើងវិញមុនដោះស្រាយ។",
    vecScanDismissLabel: "បិទសារ",
    vecClearButton: "សម្អាតលំហាត់",
    vecClearedToast: "បានសម្អាតលំហាត់",
    vecUndoButton: "ត្រឡប់វិញ",
    vecPointsHeading: "ចំណុច",
    vecAddPointButton: "+ បន្ថែមចំណុច",
    vecRemovePointLabel: "ដកចំណុច",
    vecQuestionsHeading: "សំណួរ",
    vecAddQuestionButton: "+ បន្ថែមសំណួរ",
    vecEmptyQuestionsHint: "មិនទាន់មានសំណួរទេ — ចុច «+ បន្ថែមសំណួរ»",
    vecRemoveQuestionLabel: "ដកសំណួរ",
    vecSheetTitleAdd: "បន្ថែមសំណួរ",
    vecSheetTitleEdit: "កែសម្រួលសំណួរ",
    vecSheetSaveButton: "រក្សាទុក",
    vecSheetAddConfirmButton: "បន្ថែមសំណួរ",
    vecSheetCancelButton: "បោះបង់",
    vecCatBasic: "មូលដ្ឋាន",
    vecCatProducts: "ផលគុណ & មុំ",
    vecCatGeometry: "ធរណីមាត្រ",
    vecCatSpace: "ប្លង់ & លំហ",
    vecAddPairButton: "+ បន្ថែមវ៉ិចទ័រ",
    vecAddTermButton: "+ បន្ថែមតួ",
    vecAtVertexLabel: "កែងត្រង់",
    vecVectorLabel: "វ៉ិចទ័រ",
    vecVector1Label: "វ៉ិចទ័រទី ១",
    vecVector2Label: "វ៉ិចទ័រទី ២",
    vecPointsLabel: "ចំណុច",
    vecPointLabel: "ចំណុចកាត់តាម",
    vecNormalVectorLabel: "វ៉ិចទ័រណរម៉ាល់ (a, b, c)",
    vecDirectionVectorLabel: "វ៉ិចទ័រប្រាប់ទិស",
    vecPlaneCoeffsLabel: "សមីការប្លង់ ax + by + cz + d = 0",
    vecCenterLabel: "ផ្ចិត",
    vecRadiusLabel: "កាំ R",
    vecSurfacePointLabel: "ចំណុចលើស្វ៊ែរ",
    vecDiameterLabel: "អង្កត់ផ្ចិត",
    vecPlaneMode3Pts: "៣ ចំណុច",
    vecPlaneModePointNormal: "ចំណុច + ណរម៉ាល់",
    vecPlaneModePointPerpVec: "ចំណុច + វ៉ិចទ័រកែង",
    vecLineMode2Pts: "២ ចំណុច",
    vecLineModePointDir: "ចំណុច + ទិស",
    vecLineModePointVec: "ចំណុច + វ៉ិចទ័រ",
    vecDistModeCoeffs: "មេគុណ (a,b,c,d)",
    vecDistMode3Pts: "ប្លង់ ៣ ចំណុច",
    vecSphereModeCenterRadius: "ផ្ចិត + កាំ R",
    vecSphereModeCenterPoint: "ផ្ចិត + ចំណុច",
    vecSphereModeDiameter: "អង្កត់ផ្ចិត AB",
    vecTriEquilateral: "សម័ង្ស",
    vecTriIsosceles: "សមបាត",
    vecTriRightIsosceles: "កែងសមបាត",
    vecShapeAuto: "ស្វ័យប្រវត្តិ",
    vecQuadParallelogram: "ប្រលេឡូក្រាម",
    vecQuadRectangle: "ចតុកោណកែង",
    vecQuadRhombus: "ចតុកោណស្មើ",
    vecQuadSquare: "ការេ",
    vecCoeffPlaceholder: "មេគុណ",
    vecEmptyResultTitle: "ដំណោះស្រាយវ៉ិចទ័របង្ហាញនៅទីនេះ",
    vecNoOpsError: "សូមបន្ថែមយ៉ាងតិច ១ សំណួរ មុនចុចដោះស្រាយ។",
    vecInvalidCoordError: "សូមបំពេញកូអរដោនេចំណុចទាំងអស់ឱ្យបានត្រឹមត្រូវ (ឧ. 2, -1/2, sqrt(3), -√3)។",
    vec3dOnlyHint: "គាំទ្រតែ 3D",
    vecOpLabels: {
      point_vector: "គណនាវ៉ិចទ័រ",
      magnitude: "ប្រវែង / ណម",
      dot: "ផលគុណស្កាលែ",
      orthogonal: "ពិនិត្យភាពកែង",
      right_triangle: "បង្ហាញថាត្រីកោណកែង",
      angle: "មុំរវាងវ៉ិចទ័រ",
      cross: "ផលគុណវ៉ិចទ័រ",
      collinear: "ពិនិត្យរត់ត្រង់ជួរ",
      triangle_area: "ផ្ទៃក្រឡាត្រីកោណ",
      parallelogram_area: "ផ្ទៃក្រឡាប្រលេឡូក្រាម",
      linear_combination: "បន្សំលីនេអ៊ែរ",
      midpoint: "ចំណុចកណ្តាល",
      parallelogram_vertex: "កំពូលទី ៤ ប្រលេឡូក្រាម",
      plane_equation: "សមីការប្លង់",
      line_equation: "សមីការបន្ទាត់",
      point_to_plane_distance: "ចម្ងាយពីចំណុចទៅប្លង់",
      sphere_equation: "សមីការស្វ៊ែរ",
      triangle_type: "ប្រភេទត្រីកោណ",
      coplanar: "រួមប្លង់ (៤ ចំណុច / ៣ វ៉ិចទ័រ)",
      tetrahedron_volume: "មាឌតេត្រាអែត",
      quadrilateral_type: "ប្រភេទចតុកោណ",
      unit_vector: "វ៉ិចទ័រឯកតា",
      scalar_triple_product: "ផលគុណចម្រុះ",
      parallelepiped_volume: "មាឌប្រលេឡេពីប៉ែត",
      plane_relation: "ភាពស្រប / កែងនៃប្លង់",
      point_to_line_distance: "ចម្ងាយពីចំណុចទៅបន្ទាត់",
      parallel_planes_distance: "ចម្ងាយរវាងប្លង់ស្របគ្នា",
      line_plane_intersection: "ចំណុចប្រសព្វបន្ទាត់ និងប្លង់",
    },
    fsManualTab: "វាយបញ្ចូលផ្ទាល់",
    fsScanTab: "ស្កេនលំហាត់",
    fsScanHeading: "ស្កេនលំហាត់អនុគមន៍",
    fsScanPrimaryButton: "ថត ឬជ្រើសរូបលំហាត់",
    fsScanTakePhotoButton: "ថតរូបលំហាត់",
    fsScanUploadPhotoButton: "ជ្រើសរូបភាព",
    fsScanReadingStatus: "កំពុងអានលំហាត់...",
    fsScanRetakeButton: "ស្កេនរូបថ្មី",
    fsScanRetryButton: "សាកល្បងម្តងទៀត",
    fsScanPrepareError: "មិនអាចអានឯកសាររូបភាពនេះបានទេ។ សូមជ្រើសរូបភាពផ្សេង។",
    fsScanLowConfidenceNotice:
      "សូមពិនិត្យកន្សោម និងសំណួរឡើងវិញតាមរយៈ «កែសម្រួល» មុនចុចដោះស្រាយ។",
    fsScanWarningFallback:
      "សំណួររងខ្លះត្រូវបានរំលង ឬត្រូវការពិនិត្យឡើងវិញមុនដោះស្រាយ។",
    fsScanPendingNotice:
      "មុខងារបំប្លែងរូបភាពលំហាត់អនុគមន៍នឹងដាក់ឱ្យប្រើក្នុងដំណាក់កាលបន្ទាប់។ អ្នកអាចវាយបញ្ចូលផ្ទាល់បានភ្លាមៗ។",
    fsSwitchToManualButton: "ប្ដូរទៅវាយបញ្ចូលផ្ទាល់",
    fsPrimaryFnTitle: "អនុគមន៍គោល",
    fsPrimaryFnPlaceholder: "វាយបញ្ចូល",
    fsAuxFnTitle: "អនុគមន៍ជំនួយ",
    fsAuxFnAddButton: "+ អនុគមន៍ជំនួយ",
    fsAuxFnRemoveButton: "ដកចេញ",
    fsAuxFnPlaceholder: "វាយបញ្ចូល",
    fsDomainOptionalLabel: "ដែនកំណត់បន្ថែម (បើមាន)",
    fsDomainPlaceholder: "ដែនកំណត់បន្ថែម (បើមាន)",
    fsPreviewLabel: "មើលរូបមន្តជាមុន",
    fsHintsTitle: "គេឱ្យ (បើមាន)",
    fsHintsAddButton: "+ បន្ថែម",
    fsHintsEmpty: "មិនទាន់មានគេឱ្យ",
    fsHintKindLabel: "ប្រភេទទិន្នន័យ",
    fsHintPositiveExpr: "កន្សោមវិជ្ជមាន",
    fsHintLimitGiven: "លីមីតដែលបានឱ្យ",
    fsHintApproxValue: "តម្លៃប្រហែល",
    fsHintRawNote: "កំណត់ចំណាំផ្សេងៗ",
    fsHintExprPlaceholder: "កន្សោម LaTeX (ឧ. e^x + 1)",
    fsHintTargetPlaceholder: "ចំណុចគោលដៅ (ឧ. +oo ឬ 0+)",
    fsHintValuePlaceholder: "តម្លៃលេខ (ឧ. 0 ឬ 2.72)",
    fsHintNotePlaceholder: "កំណត់ចំណាំជាភាសាខ្មែរ",
    fsCoreTasksLabel: "សំណួរ",
    fsAddPartButton: "+ បន្ថែមសំណួរ",
    fsPreSolveTitle: "ពិនិត្យសំណួរ",
    fsEditButton: "កែសម្រួល",
    fsDoneButton: "រួចរាល់",
    fsQuickDomainAria: "ឧបករណ៍បញ្ចូលដែនកំណត់",
    fsSolveButton: "ដោះស្រាយលំហាត់",
    fsSolvingButton: "កំពុងដោះស្រាយ...",
    fsActivePartsUnit: "សំណួរ",
    fsActiveHintsUnit: "គេឱ្យ",
    fsNoTasksSelected: "សូមជ្រើសរើសយ៉ាងតិច ១ សំណួរ មុនចុចដោះស្រាយ។",
    fsEmptyFunctionError: "សូមបញ្ចូលកន្សោមអនុគមន៍គោលជាមុនសិន។",
    fsSolutionHeading: "ដំណោះស្រាយ",
    fsThereforeLabel: "ដូចនេះ",
    fsUnsupportedTaskNotice: "សំណួររងនេះមិនទាន់គាំទ្រដោយស្វ័យប្រវត្តិទេ",
    fsNeedsManualNotice: "សូមពិនិត្យសំណួររងនេះដោយផ្ទាល់",
    fsVariationTableTitle: "តារាងអថេរភាព",
    fsExtremaLabel: "ចំណុចបរមា",
    fsGraphTitle: "ក្រាបនៃអនុគមន៍",
    fsGraphAsymptotesLayer: "អាស៊ីមតូត",
    fsGraphTangentsLayer: "បន្ទាត់ប៉ះ",
    fsGraphPointsLayer: "ចំណុចពិសេស",
    fsTracePointLabel: "តាមដានចំណុច",
    fsTracePointOff: "បិទ",
    fsContinuationShort: "ត",
    fsApproxNotePrefix: "តាម",
    fsEmptyResultTitle: "ដំណោះស្រាយ និងក្រាបបង្ហាញនៅទីនេះ",
    fsTaskLabels: {
      domain: "ដែនកំណត់",
      limits: "លីមីត",
      asymptotes: "អាស៊ីមតូត",
      derivative_verify: "ដេរីវេ",
      variation_table: "តារាងអថេរភាព",
      rewrite_verify: "ផ្ទៀងផ្ទាត់ទម្រង់សមមូល",
      relative_position: "ទីតាំងធៀបនៃក្រាប",
      tangent_line: "បន្ទាត់ប៉ះ",
      ivt_root: "ផ្ទៀងផ្ទាត់ឫស (តម្លៃកណ្តាល)",
      evaluate_points: "គណនាតម្លៃត្រង់ចំណុច",
      parity: "សិក្សាភាពគូ ឬសេស",
      sign_study: "សិក្សាសញ្ញា",
      auxiliary_derivative: "ដេរីវេនៃអនុគមន៍ជំនួយ",
      area: "ផ្ទៃក្រឡា",
      symmetry: "ផ្ចិតឆ្លុះ ឬ អ័ក្សឆ្លុះ",
      inflection_point: "ចំណុចរបត់",
      tangent_condition: "បន្ទាត់ប៉ះតាមលក្ខខណ្ឌ",
      root_discussion: "ពិភាក្សាចំនួនឫស f(x) = k",
    },
    fsRootTableParamCol: "តម្លៃនៃ",
    fsRootTableCountCol: "ចំនួនឫសនៃសមីការ",
    fsParamRootParam: "អក្សរប៉ារ៉ាម៉ែត្រ",
    fsSheetTitle: "បន្ថែមសំណួររង",
    fsSheetPartType: "ប្រភេទសំណួរ",
    fsSheetTargetFn: "អនុគមន៍គោលដៅ",
    fsSheetLabelField: "លេខសម្គាល់សំណួរ",
    fsSheetAddConfirm: "បន្ថែមសំណួរ",
    fsSheetCancel: "បោះបង់",
    fsParamTargetExpr: "កន្សោមគោលដៅ (LaTeX)",
    fsParamLineEq: "សមីការបន្ទាត់ (ឧ. y = x + 1)",
    fsParamRefCurveOptional: "បន្ទាត់ ឬក្រាបយោង (ទុកទទេ = អាស៊ីមតូតស្វ័យប្រវត្តិ)",
    fsParamCompareMode: "ធៀបជាមួយ",
    fsParamCompareLine: "បន្ទាត់ / ក្រាប",
    fsParamCompareFn: "អនុគមន៍ជំនួយ",
    fsParamTangentMode: "លក្ខខណ្ឌបន្ទាត់ប៉ះ",
    fsParamTangentAtX: "ត្រង់អាប់ស៊ីស",
    fsParamTangentParallel: "ស្របនឹងបន្ទាត់ ឬមេគុណប្រាប់ទិស",
    fsParamTanCondRelation: "លក្ខខណ្ឌមេគុណប្រាប់ទិស",
    fsParamTanCondSlope: "មេគុណ m",
    fsParamTanCondParallel: "ស្រប (∥)",
    fsParamTanCondPerp: "កែង (⊥)",
    fsParamTanCondSlopeInput: "តម្លៃមេគុណប្រាប់ទិស m (ឧ. -5/3)",
    fsParamTanCondLineInput: "សមីការបន្ទាត់យោង (ឧ. y = x)",
    fsParamSymMode: "ប្រភេទភាពឆ្លុះ",
    fsParamSymCenter: "ផ្ចិតឆ្លុះ I(a, b)",
    fsParamSymAxis: "អ័ក្សឆ្លុះ x = a",
    fsParamSymA: "តម្លៃ a (អាប់ស៊ីស)",
    fsParamSymB: "តម្លៃ b (អរដោនេ)",
    fsParamAbscissa: "តម្លៃអាប់ស៊ីស (ឧ. 0 ឬ 1)",
    fsParamSlope: "មេគុណប្រាប់ទិស ឬសមីការបន្ទាត់ (ឧ. 2 ឬ y = 2x + 1)",
    fsParamIntervalA: "ចុងឆ្វេង a",
    fsParamIntervalB: "ចុងស្តាំ b",
    fsParamRequireUnique: "បញ្ជាក់ភាពតែមួយគត់នៃឫស",
    fsParamPointsList: "បញ្ជីតម្លៃ x (បំបែកដោយសញ្ញាក្បៀស ឧ. 0, 1, 2)",
    fsParamDerivMode: "របៀបគណនាដេរីវេ",
    fsParamDerivCompute: "គណនាផ្ទាល់",
    fsParamDerivMatchExpr: "ផ្ទៀងផ្ទាត់នឹងកន្សោម",
    fsParamDerivMatchAux: "ផ្ទៀងផ្ទាត់ស្មើអនុគមន៍ជំនួយ",
    fsParamAsymptoteSide: "ទិសដៅត្រួតពិនិត្យ",
    fsParamSideBoth: "ទាំងពីរទិស",
    fsParamAuxName: "ឈ្មោះអនុគមន៍ជំនួយ (ឧ. h)",
    fsParamAuxExpr: "កន្សោមអនុគមន៍ជំនួយ (ឧ. h(x) = x g(x))",
    fsParamAreaLineOptional: "បន្ទាត់យោង (ស្រេចចិត្ត — លំនាំដើម y = 0)",
    fsParamValidationMissing: "សូមបំពេញទិន្នន័យចាំបាច់សម្រាប់សំណួរនេះ។",
  },
  en: {
    inputLabel: "Enter a math problem",
    inputPlaceholder: "Type here",
    examplesLabel: "Quick-try examples",
    solveButton: "Solve Problem",
    solvingButton: "Solving...",
    clearButton: "Clear",
    copyLatexLabel: "Copy",
    copiedLabel: "Copied",
    pasteLatexLabel: "Paste",
    pastedLabel: "Pasted",
    pasteFallbackPlaceholder: "Paste here...",
    pasteApplyLabel: "Apply",
    scanMathLabel: "Scan Math",
    scanReadyNotice: "Scanned — check the expression before solving",
    formulasButton: "Formulas",
    formulasTitle: "Grades 7–12 Formula Hub",
    formulaGradeAll: "All Grades (7–12)",
    formulaGradeAllShort: "All (7–12)",
    formulaGradePrefix: "Grade ",
    formulaGradeSelectLabel: "Select grade",
    formulaSearchPlaceholder: "Search formulas or chapters...",
    formulaAllTab: "All",
    formulaPinnedTab: "Pinned",
    formulaRecentLabel: "Recent",
    formulaInsert: "Insert",
    formulaInsertedToast: "Inserted into math input",
    formulaTryExample: "Try",
    formulaPinLabel: "Pin formula",
    formulaUnpinLabel: "Unpin formula",
    formulaEmptyTitle: "No matching formulas found",
    formulaEmptyReset: "Reset filters",
    formulaUnitCircleTitle: "Interactive Unit Circle",
    formulaSpecialAnglesTitle: "Special Angles Table",
    formulaCloseLabel: "Close",
    sympyVerified: "SymPy Verified",
    formalSolutionHeading: "ដំណោះស្រាយផ្លូវការ", // Formal solution heading stays Khmer
    tapStepHint: "Tap any step to reveal why it works",
    whyThisStep: "Why this step?",
    finalAnswerHeading: "ចម្លើយចុងក្រោយ",
    editProblemButton: "Edit problem",
    moreActionsLabel: "More",
    unsupportedTitle: "Problem Type Not Supported Yet",
    currentlySupportedHeading: "Currently supported topics",
    trySupportedExample: "Try a supported limit",
    emptyInputError: "Please enter a math problem first.",
    networkError:
      "Could not reach the backend server. Make sure FastAPI is running on port 8000.",
    tabs: {
      numbers: "123",
      functions: "f(x)",
      calculus: "lim / ∫",
    },
    modeSolve: "Solve",
    modeFunctionStudy: "Function Study",
    modeVectors: "Vectors",
    modeConics: "Conics",
    modeComplex: "Complex",
    complexInputPlaceholder: "Type here",
    complexScanHeading: "Scan Complex Numbers Exercise",
    complexScanReadingStatus: "Reading complex numbers exercise...",
    complexScanSuccessBanner:
      "Scan complete — please verify (+) / (-) signs and givens before solving",
    complexScanReviewNoteFallback:
      "Please double-check exponents and conjugate bars before solving.",
    complexEmptyInputError: "Please enter a complex expression or equation first.",
    complexNoQuestionsError: "Keep at least 1 question before solving.",
    complexInvalidExponentError: "Exponent n must be an integer (-100000 to 100000).",
    complexInvalidDegreeError: "Root degree n must be an integer from 2 to 12.",
    complexMaxPowersError: "You can add at most 8 power queries at once.",
    complexPickerTitle: "Add Complex Question",
    complexPowerExponentLabel: "Exponent n",
    complexPowerTargetLabel: "Target variable",
    complexRootDegreeLabel: "Root degree n",
    complexAddParamConfirmButton: "Add",
    complexExplainToggle: "Explain",
    complexHideExplainToggle: "Hide explanation",
    complexQuestionTitles: {
      algebraic_form: "Algebraic form a + bi",
      conjugate: "Complex conjugate",
      reciprocal: "Reciprocal 1/z",
      real_imag: "Real & imaginary parts",
      modulus_arg: "Modulus & argument",
      trig_form: "Trigonometric form",
      exp_form: "Exponential form",
      power: "Power (De Moivre)",
      nth_roots: "Find n-th roots",
      solve_equation: "Solve equation in ℂ",
      chained_eval: "Evaluate chained variables",
    },
    conicTypeLabels: {
      parabola: "Parabola",
      ellipse: "Ellipse",
      hyperbola: "Hyperbola",
    },
    conicScanHeading: "Scan Conics Exercise",
    conicScanReadingStatus: "Reading conics exercise...",
    conicScanSuccessBanner:
      "Scan complete — please verify (+) / (-) signs and givens before solving",
    conicEquationPlaceholder: "Enter equation",
    conicEmptyEquationError: "Please enter a conic equation first.",
    conicNoQuestionsError: "Keep at least 1 question before solving.",
    conicBackButton: "Back",
    conicConditionsHeading: "Extracted Givens",
    conicSwitchToEquationButton: "Switch to equation",
    conicAllQuestionsAdded: "All questions added",
    conicModeAnalyze: "Analyze",
    conicModeConstruct: "Construct",
    conicTangentAtPoint: "At point",
    conicTangentFromPoint: "From point",
    conicTangentParallel: "Parallel",
    conicTangentPerp: "Perp.",
    conicTangentPointLabel: "Point M(x₀, y₀)",
    conicTangentLineLabel: "Line ax + by + c = 0",
    conicTangentMissingError: "Please fill in the tangent condition fields first.",
    conicConstructPresetLabel: "Given Condition",
    conicConstructAxisLabel: "Axis Direction",
    conicAxisHorizontal: "Horizontal (Ox)",
    conicAxisVertical: "Vertical (Oy)",
    conicConstructMissingError: "Please fill in all required condition fields.",
    conicConstructUseIntercepts: "Axis intercepts",
    conicConstructUseSemiAxes: "Semi-axes a, b",
    conicConstructPresets: {
      parabola: {
        focus_directrix: "Focus F + Directrix D",
        vertex_focus: "Vertex S + Focus F",
        vertex_point: "Vertex S + Point A + Axis",
      },
      ellipse: {
        foci_sum: "Foci F₁, F₂ + Distance sum 2a",
        foci_vertices: "Foci F₁, F₂ + Vertices V₁, V₂",
        center_axes: "Center I + Semi-axes / Intercepts",
        center_focus_point: "Center I + Focus F + Point P",
      },
      hyperbola: {
        foci_diff: "Foci F₁, F₂ + Distance diff 2a",
        foci_vertices: "Foci F₁, F₂ + Vertices V₁, V₂",
        vertices_asymptotes: "Vertices V₁, V₂ + Asymptotes",
        foci_asymptotes: "Foci F₁, F₂ + Asymptotes",
        center_vertex_focus: "Center I + Vertex V + Focus F",
      },
    },
    conicQuestionTitles: {
      parabola: {
        standard_equation: "Convert to standard equation",
        elements: "Vertex, focus & axis of symmetry",
        directrix_or_asymptotes: "Directrix",
        axis_intersections: "Axis intersections",
        eccentricity: "Eccentricity",
        tangent: "Tangent line",
        unknown_points: "Find unknown point coordinate",
        graph: "Parabola graph",
      },
      ellipse: {
        standard_equation: "Convert to standard equation",
        elements: "Center, vertices & foci",
        directrix_or_asymptotes: "Directrices",
        axis_intersections: "Axis intersections",
        eccentricity: "Eccentricity",
        tangent: "Tangent line",
        unknown_points: "Find unknown point coordinate",
        graph: "Ellipse graph",
      },
      hyperbola: {
        standard_equation: "Convert to standard equation",
        elements: "Center, vertices & foci",
        directrix_or_asymptotes: "Asymptotes",
        axis_intersections: "Axis intersections",
        eccentricity: "Eccentricity",
        tangent: "Tangent line",
        unknown_points: "Find unknown point coordinate",
        graph: "Hyperbola graph",
      },
    },
    menuButtonLabel: "Menu",
    menuLanguageLabel: "Language",
    menuThemeLabel: "Theme",
    vecManualTab: "Manual Input",
    vecScanTab: "Scan Problem",
    vecScanHeading: "Scan Vector Exercise",
    vecScanReadingStatus: "Reading vector exercise...",
    vecScanSuccessBanner:
      "Scan complete — please verify (+) / (-) signs of each point before solving",
    vecScanUnsupportedHeading: "Sub-questions not supported automatically yet",
    vecScanNotesPrefix: "Note",
    vecScanWarningFallback:
      "Some non-vector parts were skipped or need sign (+) / (-) verification before solving.",
    vecScanDismissLabel: "Dismiss",
    vecClearButton: "Clear workspace",
    vecClearedToast: "Workspace cleared",
    vecUndoButton: "Undo",
    vecPointsHeading: "Points",
    vecAddPointButton: "+ Add Point",
    vecRemovePointLabel: "Remove point",
    vecQuestionsHeading: "Questions",
    vecAddQuestionButton: "+ Add Question",
    vecEmptyQuestionsHint: "No questions yet — tap \"+ Add Question\"",
    vecRemoveQuestionLabel: "Remove question",
    vecSheetTitleAdd: "Add Question",
    vecSheetTitleEdit: "Edit Question",
    vecSheetSaveButton: "Save",
    vecSheetAddConfirmButton: "Add Question",
    vecSheetCancelButton: "Cancel",
    vecCatBasic: "Basic",
    vecCatProducts: "Products & Angle",
    vecCatGeometry: "Geometry",
    vecCatSpace: "Plane & Space",
    vecAddPairButton: "+ Add Vector",
    vecAddTermButton: "+ Add Term",
    vecAtVertexLabel: "Right angle at",
    vecVectorLabel: "Vector",
    vecVector1Label: "First vector",
    vecVector2Label: "Second vector",
    vecPointsLabel: "Points",
    vecPointLabel: "Point",
    vecNormalVectorLabel: "Normal vector (a, b, c)",
    vecDirectionVectorLabel: "Direction vector",
    vecPlaneCoeffsLabel: "Plane ax + by + cz + d = 0",
    vecCenterLabel: "Center",
    vecRadiusLabel: "Radius R",
    vecSurfacePointLabel: "Surface point",
    vecDiameterLabel: "Diameter",
    vecPlaneMode3Pts: "3 Points",
    vecPlaneModePointNormal: "Point + Normal",
    vecPlaneModePointPerpVec: "Point + Perp. Vector",
    vecLineMode2Pts: "2 Points",
    vecLineModePointDir: "Point + Direction",
    vecLineModePointVec: "Point + Vector",
    vecDistModeCoeffs: "Plane (a,b,c,d)",
    vecDistMode3Pts: "3-Point Plane",
    vecSphereModeCenterRadius: "Center + Radius",
    vecSphereModeCenterPoint: "Center + Point",
    vecSphereModeDiameter: "Diameter AB",
    vecTriEquilateral: "Equilateral",
    vecTriIsosceles: "Isosceles",
    vecTriRightIsosceles: "Right-Isosceles",
    vecShapeAuto: "Auto",
    vecQuadParallelogram: "Parallelogram",
    vecQuadRectangle: "Rectangle",
    vecQuadRhombus: "Rhombus",
    vecQuadSquare: "Square",
    vecCoeffPlaceholder: "Coeff",
    vecEmptyResultTitle: "Vector solution appears here",
    vecNoOpsError: "Add at least 1 question before solving.",
    vecInvalidCoordError: "Please fill in valid coordinates for every point (e.g. 2, -1/2, sqrt(3), -√3).",
    vec3dOnlyHint: "3D only",
    vecOpLabels: {
      point_vector: "Vector Components",
      magnitude: "Magnitude / Distance",
      dot: "Dot Product",
      orthogonal: "Orthogonality",
      right_triangle: "Right Triangle Proof",
      angle: "Angle Between Vectors",
      cross: "3D Cross Product",
      collinear: "Collinearity Check",
      triangle_area: "Triangle Area",
      parallelogram_area: "Parallelogram Area",
      linear_combination: "Linear Combination",
      midpoint: "Midpoint",
      parallelogram_vertex: "Parallelogram 4th Vertex",
      plane_equation: "Plane Equation",
      line_equation: "Line Equation",
      point_to_plane_distance: "Point-to-Plane Distance",
      sphere_equation: "Sphere Equation",
      triangle_type: "Triangle Type",
      coplanar: "Coplanar (4 Points / 3 Vectors)",
      tetrahedron_volume: "Tetrahedron Volume",
      quadrilateral_type: "Quadrilateral Type",
      unit_vector: "Unit Vector",
      scalar_triple_product: "Scalar Triple Product",
      parallelepiped_volume: "Parallelepiped Volume",
      plane_relation: "Plane Relation (∥ / ⊥)",
      point_to_line_distance: "Point-to-Line Distance",
      parallel_planes_distance: "Parallel Planes Distance",
      line_plane_intersection: "Line–Plane Intersection",
    },
    fsManualTab: "Manual Input",
    fsScanTab: "Scan Problem",
    fsScanHeading: "Scan Function Exercise",
    fsScanPrimaryButton: "Take or Upload Photo",
    fsScanTakePhotoButton: "Take Photo",
    fsScanUploadPhotoButton: "Upload Photo",
    fsScanReadingStatus: "Reading exercise...",
    fsScanRetakeButton: "Scan Another",
    fsScanRetryButton: "Try Again",
    fsScanPrepareError: "Could not read this image file. Please choose another photo.",
    fsScanLowConfidenceNotice:
      "Please double-check the extracted function and tasks via Edit before solving.",
    fsScanWarningFallback:
      "Some sub-questions were skipped or need review before solving.",
    fsScanPendingNotice:
      "Photo parsing for multi-part function exercises arrives next. You can enter the function manually right now.",
    fsSwitchToManualButton: "Switch to Manual Input",
    fsPrimaryFnTitle: "Primary function",
    fsPrimaryFnPlaceholder: "Type it here",
    fsAuxFnTitle: "Auxiliary function",
    fsAuxFnAddButton: "+ Auxiliary g(x)",
    fsAuxFnRemoveButton: "Remove",
    fsAuxFnPlaceholder: "Type it here",
    fsDomainOptionalLabel: "Domain restriction (optional)",
    fsDomainPlaceholder: "Domain restriction (optional)",
    fsPreviewLabel: "Live preview",
    fsHintsTitle: "Given (optional)",
    fsHintsAddButton: "+ Add",
    fsHintsEmpty: "No given items",
    fsHintKindLabel: "Given type",
    fsHintPositiveExpr: "Positive expression",
    fsHintLimitGiven: "Given limit",
    fsHintApproxValue: "Approximation value",
    fsHintRawNote: "Raw note",
    fsHintExprPlaceholder: "Expression LaTeX (e.g. e^x + 1)",
    fsHintTargetPlaceholder: "Target (e.g. +oo or 0+)",
    fsHintValuePlaceholder: "Numeric value (e.g. 0 or 2.72)",
    fsHintNotePlaceholder: "Optional note",
    fsCoreTasksLabel: "Questions",
    fsAddPartButton: "+ Add Part",
    fsPreSolveTitle: "Pre-solve",
    fsEditButton: "Edit",
    fsDoneButton: "Done",
    fsQuickDomainAria: "Quick domain symbols",
    fsSolveButton: "Solve Problem",
    fsSolvingButton: "Solving...",
    fsActivePartsUnit: "parts",
    fsActiveHintsUnit: "given",
    fsNoTasksSelected: "Select at least 1 task before solving.",
    fsEmptyFunctionError: "Please enter the primary function first.",
    fsSolutionHeading: "Solution",
    fsThereforeLabel: "Therefore",
    fsUnsupportedTaskNotice: "This sub-question is not supported automatically",
    fsNeedsManualNotice: "Please review this sub-question manually",
    fsVariationTableTitle: "Variation Table",
    fsExtremaLabel: "Extrema",
    fsGraphTitle: "Function Graph",
    fsGraphAsymptotesLayer: "Asymptotes",
    fsGraphTangentsLayer: "Tangents",
    fsGraphPointsLayer: "Key Points",
    fsTracePointLabel: "Trace",
    fsTracePointOff: "Off",
    fsContinuationShort: "cont.",
    fsApproxNotePrefix: "using",
    fsEmptyResultTitle: "Solution and graph appear here",
    fsTaskLabels: {
      domain: "Domain",
      limits: "Limits",
      asymptotes: "Asymptotes",
      derivative_verify: "Derivative",
      variation_table: "Variation Table",
      rewrite_verify: "Verify Rewrite",
      relative_position: "Relative Position",
      tangent_line: "Tangent Line",
      ivt_root: "IVT Root Check",
      evaluate_points: "Evaluate Points",
      parity: "Parity (even/odd)",
      sign_study: "Sign of Function",
      auxiliary_derivative: "Auxiliary Derivative",
      area: "Area Under Curve",
      symmetry: "Symmetry Center / Axis",
      inflection_point: "Inflection Point",
      tangent_condition: "Tangent by Slope / Line",
      root_discussion: "Discuss Roots f(x) = k",
    },
    fsRootTableParamCol: "Value of",
    fsRootTableCountCol: "Number of real roots",
    fsParamRootParam: "Parameter letter",
    fsSheetTitle: "Add Sub-question",
    fsSheetPartType: "Question Type",
    fsSheetTargetFn: "Target Function",
    fsSheetLabelField: "Part Label",
    fsSheetAddConfirm: "Add Part",
    fsSheetCancel: "Cancel",
    fsParamTargetExpr: "Target expression (LaTeX)",
    fsParamLineEq: "Line equation (e.g. y = x + 1)",
    fsParamRefCurveOptional: "Reference line or curve (blank = auto asymptote)",
    fsParamCompareMode: "Compare with",
    fsParamCompareLine: "Line / Curve",
    fsParamCompareFn: "Auxiliary function",
    fsParamTangentMode: "Tangent condition",
    fsParamTangentAtX: "At abscissa x₀",
    fsParamTangentParallel: "Parallel to slope / line",
    fsParamTanCondRelation: "Slope / line condition",
    fsParamTanCondSlope: "Slope m",
    fsParamTanCondParallel: "Parallel (∥)",
    fsParamTanCondPerp: "Perpendicular (⊥)",
    fsParamTanCondSlopeInput: "Target slope m (e.g. -5/3)",
    fsParamTanCondLineInput: "Reference line (e.g. y = x)",
    fsParamSymMode: "Symmetry type",
    fsParamSymCenter: "Center I(a, b)",
    fsParamSymAxis: "Axis x = a",
    fsParamSymA: "Value a (x-coord)",
    fsParamSymB: "Value b (y-coord)",
    fsParamAbscissa: "Abscissa x₀ (e.g. 0 or 1)",
    fsParamSlope: "Slope or line equation (e.g. 2 or y = 2x + 1)",
    fsParamIntervalA: "Left endpoint a",
    fsParamIntervalB: "Right endpoint b",
    fsParamRequireUnique: "Verify uniqueness of root",
    fsParamPointsList: "x-values (comma-separated, e.g. 0, 1, 2)",
    fsParamDerivMode: "Derivative mode",
    fsParamDerivCompute: "Compute directly",
    fsParamDerivMatchExpr: "Verify against expression",
    fsParamDerivMatchAux: "Verify equals auxiliary function",
    fsParamAsymptoteSide: "Check side",
    fsParamSideBoth: "Both sides",
    fsParamAuxName: "Auxiliary name (e.g. h)",
    fsParamAuxExpr: "Auxiliary expression (e.g. h(x) = x g(x))",
    fsParamAreaLineOptional: "Reference line (optional — default y = 0)",
    fsParamValidationMissing: "Please fill in the required parameters.",
  },
};

#' Mean rice yield by nitrogen rate
#'
#' Mean yield (t/ha) and number of harvested plots for one season.
#' Plots that were not harvested are excluded.
#'
#' @param season `string` Season, either "dry" or "wet".
#' @measure
yield_by_nitrogen <- function(trial, season) {
  wanted <- season
  dplyr::tbl(trial, "rice") |>
    dplyr::filter(season == !!wanted, !is.na(yield)) |>
    dplyr::group_by(nitrogen) |>
    dplyr::summarise(mean_yield = mean(yield, na.rm = TRUE), plots = dplyr::n()) |>
    dplyr::arrange(nitrogen) |>
    dplyr::collect()
}

<template>
  <div class="model-credits">
    <div class="attribution">
      <span>Illustration with estimated heights · © <a href="https://www.openstreetmap.org/copyright"
        target="_blank" rel="noopener">OpenStreetMap contributors</a></span>
      <details>
        <summary>Terrain credits</summary>
        <span>Model produced using <a href="https://registry.opendata.aws/copernicus-dem/" target="_blank"
          rel="noopener">Copernicus WorldDEM-30</a> © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH
          2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved.</span>
      </details>
    </div>
  </div>
</template>

<style scoped>
.model-credits { container-type: inline-size }
.attribution { display: flex; margin: 20px 0 0; justify-content: space-between; gap: 10px; font-size: 12px; color: #4a5b65; align-items: baseline }
.attribution :is(a, summary) { text-decoration: underline; text-underline-offset: .15em; cursor: pointer }
details { text-align: right }
details[open] { max-width: 51% }
summary { white-space: nowrap; padding: 8px 0 }
@media (max-height: 520px) {
  .attribution { margin-top: 8px }
}
@container (max-width: 570px) {
  .attribution { flex-direction: column; align-items: center; text-align: center; text-wrap: balance; gap: 2px; margin-top: 17px }
  details { text-align: center }
  details[open] { max-width: 100% }
}
</style>

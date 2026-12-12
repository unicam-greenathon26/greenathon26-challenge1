import { test, expect } from '@playwright/test'

test('both soles stay on the folding map through a banked turn and back on the hill after landing', async ({ page }) => {
  await page.route('**/api/**', route => route.abort())
  await page.goto('/game/index.html')
  const result = await page.evaluate(async () => {
    const { Scene, Vector3, Matrix4 } = await import('./vendor/three.module.min.js')
    const { createGuide, RUN } = await import('./js/guide.js')
    const { ground } = await import('./js/grade.js')
    const scene = new Scene()
    const { person, ready, plant, animate } = createGuide(scene)
    await ready
    const ride = person.getObjectByName('Ride')
    const board = ride.getObjectByName('Glider')
    const boots = []
    person.traverse(part => {
      if (part.isMesh && part.userData.name?.startsWith('Boot')) boots.push(part)
    })
    const inverse = new Matrix4(), point = new Vector3()
    let clearance = 1, contact = 0, prior = 0, step = 0, left = 0, right = 0
    const x = -228, z = 171, hill = ground(x,z)
    person.position.set(x, hill + .057, z)
    function sample(speed, turn = 0) {
      const amount = animate(speed, 1/60, false, turn)
      step = Math.max(step, Math.abs(prior - amount))
      prior = amount
      person.rotation.y += turn/60
      plant(hill)
      scene.updateMatrixWorld(true)
      inverse.copy(ride.matrixWorld).invert()
      for (const boot of boots) {
        let sole = Infinity
        const positions = boot.geometry.attributes.position
        for (let i = 0; i < positions.count; i++) {
          point.fromBufferAttribute(positions, i).applyMatrix4(boot.matrixWorld)
          clearance = Math.min(clearance, point.y - ground(point.x,point.z) - .057)
          sole = Math.min(sole, point.applyMatrix4(inverse).y)
        }
        if (amount > .9999) contact = Math.max(contact, Math.abs(sole))
      }
      return ride.parent.rotation.z
    }
    for (let i=0; i<30; i++) sample(RUN)
    const hidden = !board.visible
    for (let i=0; i<120; i++) left = Math.min(left, sample(17, 1.21))
    const unfolded = board.visible && board.scale.x > .9999
    for (let i=0; i<120; i++) right = Math.max(right, sample(17, -1.21))
    for (let i=0; i<80; i++) sample(i < 37 ? RUN : 0)
    return { boots: boots.length, hidden, unfolded, folded: !board.visible, clearance, contact, step, left, right }
  })
  expect(result).toMatchObject({ boots: 2, hidden: true, unfolded: true, folded: true })
  expect(result.clearance).toBeGreaterThan(-.003)
  expect(result.contact).toBeLessThan(.001)
  expect(result.step).toBeLessThan(.08)
  expect(result.left).toBeLessThan(-.12)
  expect(result.right).toBeGreaterThan(.12)
})

test('only longer journeys take off and they can be interrupted, reversed or skipped', async ({ page }) => {
  await page.route('**/api/**', route => route.abort())
  await page.goto('/game/index.html')
  const result = await page.evaluate(async () => {
    const { createTown } = await import('./js/town.js')
    const canvas = { clientWidth: 844, clientHeight: 390 }
    const heights = [], dock = 80
    let paused = false, rotation, turn = 0, margin = Infinity
    const renderer = {
      capabilities: { getMaxAnisotropy: () => 1 },
      shadowMap: {},
      render(scene, camera) {
        const ride = scene.getObjectByName('Ride')
        const person = ride.parent.parent
        const board = ride.getObjectByName('Glider')
        if (rotation) turn = Math.max(turn, rotation.angleTo(person.quaternion))
        rotation = person.quaternion.clone()
        heights.push(board.visible ? board.scale.x : 0)
        if (!board.visible) return
        board.updateWorldMatrix(true, true)
        const point = person.position.clone()
        board.traverse(mesh => {
          if (!mesh.isMesh) return
          const positions = mesh.geometry.attributes.position
          // The corners of each mesh must clear the bottom controls.
          for (let i=0; i<positions.count; i++) {
            point.fromBufferAttribute(positions,i).applyMatrix4(mesh.matrixWorld).project(camera)
            margin = Math.min(margin, (1+point.y)*.5*canvas.clientHeight-dock)
          }
        })
      },
    }
    const town = await createTown({ renderer, canvas, isPaused: () => paused,
      props: [
        { id: 'bonfire', at: 24, height: 3, side: 4.5 },
        { id: 'sword', at: -12, height: 4.8, side: 3.6, img: 'assets/street/sword_real.webp' },
      ],
    })
    await town.ready
    town.setDock(dock)
    function frames(n) { for (let i=0; i<n; i++) town.update(1/30) }
    async function go(s) {
      heights.length = 0
      const arrival = town.walkTo(s)
      for (let i=0; i<600 && town.s !== s; i++) frames(1)
      frames(15)
      if (town.s !== s || !await arrival) throw Error('Missed stop ' + s)
      return heights.filter((v,i) => v > .5 && heights[i-1] <= .5).length
    }
    town.place(586.25)
    frames(1)
    const near = await go(592.5)
    const long = await go(707.05)
    const landed = heights.at(-1) === 0
    const back = await go(592.5)
    const trip = town.walkTo(707.05)
    frames(66)
    const before = heights.at(-1)
    town.setInput(0,-1)
    frames(20)
    const cancelled = !await trip && heights.at(-1) === 0
    town.stop()
    town.walkTo(707.05)
    frames(72)
    const resumed = heights.at(-1)
    paused = true
    rotation = null
    frames(1)
    const skipped = heights.at(-1) === 0 && town.s === 707.05
    return { near, long, landed, back, before, cancelled, resumed, skipped, turn, margin }
  })
  expect(result).toMatchObject({ near: 0, long: 1, landed: true, back: 1, before: 1, cancelled: true, resumed: 1, skipped: true })
  expect(result.turn).toBeLessThan(.161)
  expect(result.margin).toBeGreaterThan(7)
})
